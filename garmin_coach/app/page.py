"""Page « Séance du jour » : la séance à suivre pendant l'entraînement, hors de l'appli Home Assistant.

Servie par le serveur HTTPS de l'add-on (port 8766), derrière le proxy NGINX existant, à l'adresse
    https://<domaine>/<jeton de la page>/mcp/seance/
Le jeton est propre à chaque athlète (voir athletes.PageToken) et n'ouvre que la LECTURE de ses séances
(semaine en cours et suivante). Il est distinct du jeton du serveur MCP, qui n'apparaît jamais ici.

La page s'installe sur l'écran d'accueil (manifest + service worker), fonctionne hors ligne avec les données
du dernier chargement et garde l'écran allumé pendant la séance.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from starlette.responses import FileResponse, RedirectResponse, Response

from .fiches import distance_prevue, iso_week
from .panel import render_md

LOG = logging.getLogger("garmin_coach.page")
STATIC = Path(__file__).parent / "static"
_CHEMIN = re.compile(r"^/([A-Za-z0-9_-]{32,})/mcp/seance(/[A-Za-z0-9._-]*)?$")

ENTETES = {
    # Le jeton est dans l'URL : il ne doit jamais partir dans un Referer ni être indexé.
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                                "script-src 'self' 'unsafe-inline'; connect-src 'self'; base-uri 'none'; "
                                "frame-ancestors 'none'; form-action 'none'"),
}

FICHIERS = {
    "/sw.js": ("page-sw.js", "text/javascript; charset=utf-8"),
    "/icon.svg": ("page-icon.svg", "image/svg+xml"),
}


def donnees(A: Any, today: date | None = None) -> dict[str, Any]:
    """Séances de la semaine en cours et de la suivante, prêtes à afficher (sans appel à Garmin)."""
    today = today or date.today()
    seances = []
    for week in (iso_week(today), iso_week(today + timedelta(days=7))):
        for s in A.suivi.statuts(week, today):
            f = s["fiche"]
            item = {
                "id": s["id"], "date": s["date"], "date_initiale": s.get("date_initiale"),
                "statut": s["statut"], "sport": s["sport"], "intensite": s["intensite"],
                "titre": f.get("titre"), "resume": f.get("resume"), "commune": bool(f.get("commune")),
                "structure": f.get("structure") or None, "html": render_md(f.get("contenu", "")),
            }
            dp = distance_prevue(f.get("structure"))
            if dp:
                item["distance_prevue_m"] = dp
            seances.append(item)
    return {
        "athlete": A.id, "nom": A.nom, "aujourdhui": today.isoformat(),
        "genere": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seances": seances,
    }


def manifest(A: Any) -> dict[str, Any]:
    return {
        "name": f"Séance du jour · {A.nom}",
        "short_name": "Séance",
        "description": "Ta séance du coach, à suivre pendant l'entraînement.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "portrait",
        "background_color": "#111418",
        "theme_color": "#0f766e",
        "icons": [{"src": "icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}],
    }


class PageRouter:
    """Envoie les URL de la page vers elle (si le jeton correspond à un athlète) et tout le reste au serveur MCP."""

    def __init__(self, suivant, equipe: Any) -> None:
        self.suivant, self.equipe = suivant, equipe

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            m = _CHEMIN.match(scope.get("path", ""))
            if m:
                A = self.equipe.par_jeton_page(m.group(1))
                if A is not None:
                    return await self.servir(A, m.group(2), scope, receive, send)
        return await self.suivant(scope, receive, send)

    async def servir(self, A: Any, sous: str | None, scope, receive, send):
        methode = scope.get("method")
        if methode not in ("GET", "HEAD"):
            rep: Response = Response("Méthode non autorisée", status_code=405, headers=ENTETES)
        elif sous is None:
            rep = RedirectResponse(scope["path"] + "/", status_code=301, headers=ENTETES)
        elif sous == "/":
            rep = FileResponse(STATIC / "seance.html", headers={**ENTETES, "Cache-Control": "no-cache"})
        elif sous == "/api":
            try:
                corps = donnees(A)
                rep = Response(json.dumps(corps, ensure_ascii=False), media_type="application/json",
                               headers={**ENTETES, "Cache-Control": "no-store"})
            except Exception as exc:  # noqa: BLE001
                LOG.warning("Page séance (%s) : %s", A.id, exc)
                rep = Response('{"erreur": "indisponible"}', status_code=500, media_type="application/json",
                               headers=ENTETES)
        elif sous == "/manifest.webmanifest":
            rep = Response(json.dumps(manifest(A), ensure_ascii=False), media_type="application/manifest+json",
                           headers={**ENTETES, "Cache-Control": "no-cache"})
        elif sous in FICHIERS:
            nom, type_ = FICHIERS[sous]
            rep = FileResponse(STATIC / nom, media_type=type_, headers={**ENTETES, "Cache-Control": "no-cache"})
        else:
            rep = Response("Not found", status_code=404, headers=ENTETES)
        if sous == "/":
            LOG.info("Page séance ouverte (%s)", A.id)
        return await rep(scope, receive, send)
