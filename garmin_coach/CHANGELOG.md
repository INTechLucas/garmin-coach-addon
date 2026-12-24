# Changelog

## 0.6.4
- Panneau : bouton « Hors plan » sur les séances reconnues, pour détacher soi-même une activité associée à tort.
  La séance redevient à faire (et revient sur la montre) ; « C'était une séance du plan » permet d'annuler.
- Après ce détachement, une autre activité déjà enregistrée un autre jour n'est plus associée d'office à la
  séance libérée (cas de Lucas : l'aller détaché, le retour prenait aussitôt sa place).

## 0.6.3
- Natation : les éducatifs, les jambes et la planche (mode exercice) sont envoyés avec une fin « distance ».
  En mode exercice, la montre ne compte pas les longueurs et n'arrête pas l'étape d'elle-même : on appuie
  sur LAP quand c'est fini et elle enregistre la distance prévue. Avec une fin LAP, ces étapes étaient
  enregistrées à 0 m sans que la montre demande la distance (retour de Lucas).
- Natation : une nage en type « recup » est envoyée comme une nage normale, sinon Garmin la compte comme du
  repos et sa distance est perdue.

## 0.6.2
- Page « Séance du jour » plus compacte (retour de Lucas) : une ligne par exercice ou par bloc répété
  (« 4 × Tractions lestées × 5 »), les supersets regroupés en un bloc « 3 × tours de : … », gauche et droite
  fusionnés (« × 8 / côté »), la durée du repos rappelée dans le bloc. Une case à cocher par bloc.
- Minuteur de repos retiré (la montre s'en charge).
- Panneau, onglet Montre : sur Android, « Ouvrir la page » passe le lien au navigateur du téléphone au lieu
  de l'ouvrir dans l'appli Home Assistant.

## 0.6.1
- Ressenti des séances de renfo et de crossfit : un champ de charge par exercice, pré-rempli avec la charge
  prévue (comme la distance réelle en natation). Gauche et droite sont regroupés ; « + exercice ajouté » pour
  un exercice hors programme. Les charges remontent au coach (get_suivi_semaine, list_evenements) avec l'écart
  au prévu.
- Structure des séances : champ `nom` facultatif par étape (nom court en français de l'exercice), utilisé comme
  libellé du champ de charge ; sinon le nom du catalogue Garmin.

## 0.6.0
- Page « Séance du jour » hors de l'appli Home Assistant : `https://<domaine>/<jeton de la page>/mcp/seance/`,
  un lien personnel par athlète (onglet Montre du panneau : ouvrir, copier, changer le lien). Elle passe par la
  règle NGINX existante, rien à configurer.
  - Étapes de la séance à cocher (séries dépliées : 1/4, 2/4…), étape en cours mise en avant, progression.
  - Écran gardé allumé (bouton 🔆), installation sur l'écran d'accueil, fonctionne hors ligne avec le dernier
    chargement. Fiche complète du coach dépliable. Semaine en cours et suivante.
  - Lecture seule ; le jeton est distinct de celui du serveur MCP, n'est jamais envoyé en Referer ni indexé.
- Nouvelle option `url_externe` (adresse publique utilisée pour construire le lien).
- `publish_fiche` : mise à jour partielle d'une fiche existante (titre, contenu, résumé, date facultatifs avec
  `id`), par exemple pour ne changer que les notes des étapes envoyées sur la montre.

## 0.5.5
- Natation : champ « Distance réelle nagée » dans le ressenti, pré-rempli avec la distance prévue de la
  séance (sinon celle de la montre). Il remonte au coach (get_suivi_semaine, list_evenements) et prime sur
  la distance de la montre.
- Distance prévue d'une séance de natation calculée depuis sa structure (`distance_prevue_m`, `distance_m`
  ou « 200 m - … » en tête de note), répétitions comprises.
- Envoi montre, natation : plus jamais de fin automatique à la distance. Chaque nage se termine par LAP, la
  distance prévue s'affiche en tête de l'étape ; jambes à la planche et éducatifs en mode exercice.

## 0.5.4
- Onglet Semaine : le « Résumé du coach » devient une fiche déroulable, comme les séances. Replié par
  défaut, il affiche le titre et le résumé de la semaine ; il reste ouvert quand le panneau se rafraîchit.

## 0.5.3
- La liseuse (add-on « Liseuse ») peut déplacer une séance, la faire aujourd'hui, la marquer faite et
  saisir le ressenti, via le réseau interne de Home Assistant.

## 0.5.2
- Lecture du planning de la semaine et des fiches ouverte aux autres add-ons (réseau interne de
  Home Assistant, lecture seule), pour l'add-on « Liseuse » de la liseuse Kobo.

## 0.5.1
- Le panneau Coach est visible par les utilisateurs non administrateurs.

## 0.5.0
- Plusieurs athlètes (binôme de swimrun) : option `athletes` (id, nom, clé API Garmin, utilisateurs Home Assistant).
  Chaque athlète a ses fiches, son suivi, ses .fit et sa connexion montre.
- Nouvelle arborescence : `share/garmin-coach/athletes/<id>/coach` et `.../fit`, jetons montre dans
  `/data/athletes/<id>/garmin_connect`. Les données v0.4 sont déplacées automatiquement vers le premier athlète.
- Outils MCP : paramètre `athlete` sur tous les outils (défaut : le premier athlète), nouvel outil `list_athletes`.
- Séances en binôme : `publish_fiche(commune=true)` avec le même id chez chaque partenaire ; badge « 👥 avec … »
  dans le panneau ; un déplacement depuis le panneau suit chez le partenaire (événement dans sa file).
- Panneau : affiche l'athlète correspondant au compte Home Assistant connecté, avec un sélecteur pour voir l'autre.
- L'ancienne option `garmin_api_key` reste lue pour le premier athlète s'il n'a pas de clé dans la liste.

## 0.4.0
- Envoi des séances vers la montre : chaque séance publiée avec une `structure` devient un entraînement
  « Coach · … » dans le calendrier Garmin Connect, au jour prévu (semaine en cours et suivante).
  Déplacement, modification et nettoyage des semaines terminées suivent automatiquement.
- Règles d'exécution : course → échauffement terminé par LAP puis blocs automatiques ; natation → repos
  terminés par LAP ; renfo → séries en répétitions (LAP) et repos chronométrés, exercices du catalogue
  Garmin ; crossfit → blocs chronométrés (HIIT, repli en cardio si besoin).
- Nouvel onglet « Montre » : connexion à Garmin Connect (double authentification gérée), seuls les jetons
  sont conservés dans `/data` ; synchro manuelle, état des envois.
- Bouton « Je la fais maintenant » sur les séances de la semaine.
- Navigation vers la semaine suivante dans l'onglet Semaine.
- Outils MCP : `publish_fiche(structure=…)`, `etat_montre`, `synchroniser_montre`, `chercher_exercice`.
- Dépendance : `garminconnect` 0.3.20 (bibliothèque non officielle).

## 0.3.0
- Panneau : planning de la semaine jour par jour. Chaque séance prévue indique son statut (faite, prévue,
  aujourd'hui, non faite), l'activité Garmin associée avec un mini-bilan (distance, durée, allure, FC
  comparée à la cible « FC ≤ … ») et les alertes d'enchaînement.
- Association automatique des activités Garmin aux séances, même faites un autre jour de la semaine
  (même type de séance, au plus 2 jours d'avance). Correction possible : « C'était une séance du plan ».
- Ressenti après séance : effort perçu 1–10, douleurs, note libre.
- Déplacement d'une séance dans la semaine, avec aperçu des enchaînements à risque avant de valider.
- « Faite sans montre » pour une séance non enregistrée.
- Synchro en tâche de fond toutes les 30 min et file d'événements à traiter par le coach.
- Nouveaux outils MCP : `get_suivi_semaine`, `list_evenements`, `marquer_evenements_traites`,
  `modifier_seance` ; `publish_fiche` accepte `sport` et `intensite` pour les séances.
- Message de démarrage sans le port 8766.

## 0.2.0
- Nouveau panneau « Coach » dans la barre latérale de Home Assistant (Ingress) : résumé de la semaine
  en page d'accueil (fiche du coach, volume par sport, forme jour par jour, activités), onglets Séances
  et Analyses. Accessible uniquement via Home Assistant.
- Nouveaux outils MCP pour le coach : `publish_fiche`, `list_fiches`, `get_fiche`, `delete_fiche`.
  Les fiches sont stockées dans `share/garmin-coach/coach/` (JSON + copie Markdown lisible).

## 0.1.1
- Les fichiers .fit sont rangés dans `share/garmin-coach/fit` (visibles via Samba) ; ceux de `/data/fit` sont déplacés automatiquement.
- `get_wellness` renvoie un résumé compact par jour (sommeil, VFC, journée) ; `brut=True` pour les données complètes.
- Valeurs arrondies dans `list_activities` et `get_activity_laps` ; calories par tour.
- Journal : IP réelle du client quand la requête passe par le proxy NGINX.

## 0.1.0
- Première version : lecture des activités, tours et séries .fit, sommeil, VFC, VO2max.
