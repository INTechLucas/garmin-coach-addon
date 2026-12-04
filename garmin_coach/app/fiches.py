"""Stockage des fiches de coaching (résumés de semaine, séances, analyses, plan).

Une fiche = un fichier JSON dans <dossier>/<type>/<id>.json, plus une copie .md lisible
à côté (pratique depuis le partage Samba). Écritures atomiques, verrou global.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver.exceptions import ToolError

TYPES = {
    "semaine": "Résumé de la semaine",
    "seance": "Séance",
    "analyse": "Analyse",
    "plan": "Plan d'entraînement",
}
_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
_WEEK = re.compile(r"^\d{4}-W\d{2}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MAX_CONTENT = 60_000
SPORTS_SEANCE = ("course", "natation", "swimrun", "renfo", "velo")
INTENSITES = ("facile", "dure", "longue", "force", "renfo", "technique")


def iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def week_bounds(week: str) -> tuple[date, date]:
    y, w = int(week[:4]), int(week[6:])
    start = date.fromisocalendar(y, w, 1)
    return start, date.fromisocalendar(y, w, 7)


def slugify(text: str) -> str:
    text = text.lower()
    for a, b in (("àâä", "a"), ("éèêë", "e"), ("îï", "i"), ("ôö", "o"), ("ùûü", "u"), ("ç", "c")):
        for ch in a:
            text = text.replace(ch, b)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:60] or "fiche"


class FicheStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        self._lock = threading.RLock()
        for t in TYPES:
            (root / t).mkdir(parents=True, exist_ok=True)

    # ---- validation -------------------------------------------------------
    @staticmethod
    def _check_type(type_: str) -> str:
        if type_ not in TYPES:
            raise ToolError(f"type doit être l'un de : {', '.join(TYPES)}")
        return type_

    @staticmethod
    def _check_id(fiche_id: str) -> str:
        if not _ID.match(fiche_id or ""):
            raise ToolError("id invalide : minuscules, chiffres et tirets uniquement (80 caractères max)")
        return fiche_id

    # ---- lecture ----------------------------------------------------------
    def _path(self, type_: str, fiche_id: str) -> Path:
        return self.root / type_ / f"{fiche_id}.json"

    def get(self, type_: str, fiche_id: str) -> dict[str, Any] | None:
        p = self._path(self._check_type(type_), self._check_id(fiche_id))
        if not p.exists():
            return None
        return json.loads(p.read_text(encoding="utf-8"))

    def list(self, type_: str | None = None, semaine: str | None = None) -> list[dict[str, Any]]:
        types = [self._check_type(type_)] if type_ else list(TYPES)
        out = []
        for t in types:
            for p in (self.root / t).glob("*.json"):
                try:
                    f = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if semaine and f.get("semaine") != semaine:
                    continue
                out.append(f)
        out.sort(key=lambda f: (f.get("date") or "", f.get("mis_a_jour") or ""), reverse=True)
        return out

    # ---- écriture ---------------------------------------------------------
    def save(self, *, type_: str, titre: str, contenu: str, resume: str | None = None,
             date_: str | None = None, semaine: str | None = None, fiche_id: str | None = None,
             sport: str | None = None, intensite: str | None = None,
             structure: dict[str, Any] | None = None, commune: bool | None = None) -> dict[str, Any]:
        self._check_type(type_)
        if sport and sport not in SPORTS_SEANCE:
            raise ToolError(f"sport doit être l'un de : {', '.join(SPORTS_SEANCE)}")
        if intensite and intensite not in INTENSITES:
            raise ToolError(f"intensite doit être l'une de : {', '.join(INTENSITES)}")
        titre = (titre or "").strip()
        if not titre:
            raise ToolError("titre obligatoire")
        if len(contenu or "") > MAX_CONTENT:
            raise ToolError(f"contenu trop long ({len(contenu)} caractères, max {MAX_CONTENT})")
        if date_ and not _DATE.match(date_):
            raise ToolError("date attendue au format AAAA-MM-JJ")
        if semaine and not _WEEK.match(semaine):
            raise ToolError("semaine attendue au format AAAA-Wss (ex. 2026-W47)")
        if not semaine and date_:
            semaine = iso_week(date.fromisoformat(date_))
        if type_ == "semaine":
            if not semaine:
                semaine = iso_week(date.today())
            fiche_id = fiche_id or semaine.lower()
            date_ = date_ or week_bounds(semaine)[0].isoformat()
        if not fiche_id:
            fiche_id = f"{date_ or date.today().isoformat()}-{slugify(titre)}"
        self._check_id(fiche_id)

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._lock:
            old = self.get(type_, fiche_id)
            fiche = {
                "id": fiche_id,
                "type": type_,
                "titre": titre,
                "resume": (resume or "").strip() or None,
                "date": date_,
                "semaine": semaine,
                "contenu": contenu,
                "cree_le": old["cree_le"] if old else now,
                "mis_a_jour": now,
            }
            if type_ == "seance":
                fiche["sport"] = sport or (old or {}).get("sport")
                fiche["intensite"] = intensite or (old or {}).get("intensite")
                # structure de l'entraînement montre : conservée si non fournie, {} pour la retirer
                st = (old or {}).get("structure") if structure is None else (structure or None)
                if st:
                    fiche["structure"] = st
                # séance commune du binôme (même id chez chaque partenaire) : conservée si non précisée
                if (old or {}).get("commune") if commune is None else commune:
                    fiche["commune"] = True
            self._write(fiche)
        return {"id": fiche_id, "type": type_, "statut": "mise à jour" if old else "créée", "semaine": semaine}

    def _write(self, fiche: dict[str, Any]) -> None:
        p = self._path(fiche["type"], fiche["id"])
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(fiche, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
        p.with_suffix(".md").write_text(f"# {fiche['titre']}\n\n{fiche['contenu']}\n", encoding="utf-8")

    def patch(self, type_: str, fiche_id: str, *, date_: str | None = None, semaine: str | None = None,
              **meta: Any) -> dict[str, Any]:
        """Modifie la date ou les métadonnées d'une fiche sans toucher à son contenu."""
        with self._lock:
            f = self.get(type_, fiche_id)
            if f is None:
                raise ToolError(f"Aucune fiche {type_}/{fiche_id}")
            if date_:
                if not _DATE.match(date_):
                    raise ToolError("date attendue au format AAAA-MM-JJ")
                f["date"] = date_
                f["semaine"] = semaine or iso_week(date.fromisoformat(date_))
            for k, v in meta.items():
                if v is not None:
                    f[k] = v
            f["mis_a_jour"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            self._write(f)
        return f

    def delete(self, type_: str, fiche_id: str) -> bool:
        p = self._path(self._check_type(type_), self._check_id(fiche_id))
        with self._lock:
            if not p.exists():
                return False
            p.unlink()
            p.with_suffix(".md").unlink(missing_ok=True)
        return True


_DIST_NOTE = re.compile(r"^\s*(\d{2,5})\s*m\b")


def distance_prevue(structure: dict[str, Any] | None) -> int | None:
    """Distance prévue (m) d'une séance de natation : somme des nages (repos exclus), répétitions comprises.
    Lit distance_prevue_m, sinon distance_m, sinon la distance écrite en tête de la note (« 200 m - … »)."""
    if not isinstance(structure, dict) or structure.get("sport") != "natation":
        return None

    def tot(etapes: list[Any]) -> int:
        n = 0
        for e in etapes or []:
            if not isinstance(e, dict):
                continue
            if e.get("type") == "repeter":
                n += int(e.get("fois") or 0) * tot(e.get("etapes") or [])
            elif e.get("type") != "repos":
                d = e.get("distance_prevue_m") or e.get("distance_m")
                if not d:
                    m = _DIST_NOTE.match(str(e.get("note") or ""))
                    d = int(m.group(1)) if m else 0
                n += int(d or 0)
        return n

    total = tot(structure.get("etapes") or [])
    return total or None


def charges_prevues(structure: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Exercices chargés d'une séance de renfo ou de crossfit, pour le ressenti (comme la distance en natation).

    Une ligne par exercice (gauche et droite fusionnés : même exercice, même charge), dans l'ordre de la séance :
    {cle, libelle, prevue_kg, detail}. Libellé : champ `nom` de l'étape (court, en français), sinon le nom de
    l'exercice du catalogue Garmin. Seules les étapes en répétitions ou avec une charge sont retenues (pas le
    gainage en durée, ni le cardio)."""
    if not isinstance(structure, dict) or structure.get("sport") not in ("renfo", "crossfit"):
        return []
    out: dict[str, dict[str, Any]] = {}

    def walk(etapes: list[Any], fois: int) -> None:
        for e in etapes or []:
            if not isinstance(e, dict):
                continue
            if e.get("type") == "repeter":
                walk(e.get("etapes") or [], fois * int(e.get("fois") or 1))
                continue
            if e.get("type") == "repos" or not (e.get("reps") or e.get("charge_kg")):
                continue
            libelle = str(e.get("nom") or e.get("exercice") or "").strip()[:80]
            if not libelle:
                continue
            kg = e.get("charge_kg")
            cle = libelle.lower()
            if cle in out:
                continue  # 2e côté (gauche / droite) ou série déjà vue
            detail = f"{fois} × {e['reps']}" if e.get("reps") else None
            out[cle] = {"cle": cle, "libelle": libelle, "prevue_kg": float(kg) if kg else None, "detail": detail}

    walk(structure.get("etapes") or [], 1)
    return list(out.values())
