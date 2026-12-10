# Intégration — envoyer un dossier au pipeline VeriClaim depuis un système de gestion des sinistres

Ce document décrit la couture d'intégration **telle qu'elle existe** dans `vericlaim/api.py` (FastAPI). Le système de
gestion des sinistres de l'assureur reste maître du dossier : il appelle VeriClaim, reçoit une recommandation
traçable, et garde la décision finale. Prototype sur données synthétiques : aucune sortie n'est une décision
d'assurance réelle.

## 1. Démarrer l'API

```powershell
pip install -r requirements.txt     # FastAPI est inclus
pip install uvicorn                 # uniquement pour servir l'API
uvicorn vericlaim.api:app --host 127.0.0.1 --port 8000
```

* Documentation interactive : `http://127.0.0.1:8000/docs`
* Schéma OpenAPI généré par FastAPI : `http://127.0.0.1:8000/openapi.json` (copie versionnée : `docs/openapi.json`)
* Même chaîne déterministe que la CLI : hors ligne, sans clé d'API, mêmes seuils (`models/thresholds.json`).

## 2. Contrat de `POST /claims`

**Requête** : `Content-Type: application/json`, un objet JSON au format `claims.json` du kit, ou au format
`claim.json`, normalisé de la même façon.

| champ | obligatoire | rôle |
|---|---|---|
| `claim_id` | oui | identifiant du dossier ; absent → dossier invalide (voir § 4) |
| `policy_id` | oui* | police du référentiel `data/synthetic-dataset/policies.json` (*ou police en ligne `policy{}`) |
| `incident.date`, `incident.type`, `incident.description` | date et type ou description | événement déclaré |
| `estimated_amount_eur` | non | montant déclaré par l'assuré |
| `declared_at` | non | date de déclaration |
| `attachments` | non | chemins des pièces, **résolus depuis `data/synthetic-dataset/`** et confinés au dossier `data/` |

**Réponse 200** : un objet avec cinq clés.

| clé | contenu |
|---|---|
| `decision` | `claim_id`, `decision` (`covered` / `not_covered` / `undetermined`), `route` (`automatic` / `human_review` / `fraud_review`), `fraud_score`, `fraud_risk`, `fraud_signals`, `eligible_amount_eur`, `citations` (ids `ev-*` + clauses `C-xx`), `confidence`, `needs_human_review`, `explanation`, `reasoning_steps`, `error_states`, `disclaimer` |
| `evidence_store` | l'EvidenceStore au format du schéma amont `contracts/evidence-store.schema.json` |
| `error_states` | états rencontrés pendant le run (`invalid_input`, `low_quality`, `extraction_failed`, `citation_invalid`, `needs_human_review`) |
| `audit` | `evidence_store_sha256` : empreinte d'audit de l'EvidenceStore canonique (voir `vericlaim/audit.py`) |
| `latency_ms` | durée du run |
| `trace` | étapes du graphe : `step`, `status`, `state`, `detail` |

## 3. Codes de réponse (vérifiés sur un serveur local)

| code | quand | corps |
|---|---|---|
| **200** | tout dossier traité, **y compris invalide ou incomplet** | décision, EvidenceStore, états, trace |
| **400** | une pièce jointe pointe hors du dossier `data/` (par exemple `../../../../Windows/win.ini`) | `{"detail": "attachment path outside the data folder: …"}` |
| **422** | le corps n'est pas un objet JSON (JSON mal formé, tableau…) | erreur de validation FastAPI (`json_invalid`, `dict_type`) |
| **404** | `POST /cases/{claim_id}` avec un cas inconnu | `{"detail": "unknown case …"}` |

### Routes de lecture utiles à un client

* `GET /files` : pièces lisibles par le serveur, avec le chemin à utiliser dans `attachments`.
* `GET /policies` : polices du référentiel synthétique.
* `GET /health` : état et seuils actifs.

### Onglet « Analyser un dossier » du portail et CORS

L'onglet **Analyser un dossier** du portail (`results/portal/index.html`, ouvert par double-clic) est un client de cette
API. On y compose un dossier à partir des pièces disponibles sur le serveur (`GET /files`), sans téléversement de
fichiers : formulaire, chargement d'un cas de test, contrôles avant envoi, puis `POST /claims` et affichage de la réponse (décision, citations
cliquables, preuves, empreinte, trace). Le portail n'appelle l'API **que sur clic** (« Vérifier l'API », « Lancer
l'analyse ») ; si elle ne répond pas, il affiche la commande de démarrage. CORS n'autorise que l'origine `null` (page
ouverte en `file://`) et `http://127.0.0.1:8000` / `http://localhost:8000` ; l'API est prévue pour écouter sur
`127.0.0.1` uniquement. Aucun résultat n'est enregistré (pas de persistance).

## 4. Comportement face à un dossier invalide

Un dossier invalide n'est **pas** une erreur HTTP. C'est un état métier : le pipeline renvoie 200, avec
`decision = undetermined`, `route = human_review`, `error_states = ["invalid_input", "needs_human_review"]`, et une
citation vers la preuve `ev-form-intake-invalid`, qui explique le motif (par exemple `missing claim_id`). Le système
appelant peut donc toujours ranger le dossier dans une file de revue humaine, sans gérer d'exception. Une pièce
illisible, une photo floue ou une sortie d'arbitre invalide suivent la même règle : un état, jamais un crash.

## 5. Commande prête à copier

**bash / Git Bash / macOS / Linux** (serveur démarré, depuis n'importe quel dossier) :

```bash
curl -s -X POST http://127.0.0.1:8000/claims \
  -H "Content-Type: application/json" \
  -d '{"claim_id":"API-DEMO-001","policy_id":"POL-SYN-AUTO-001","estimated_amount_eur":1850,"incident":{"date":"2026-11-17","type":"collision","description":"Lateral impact while parking."},"attachments":["../sample-claim/damage-left-side.svg","../sample-claim/repair-estimate.txt"]}'
```

**PowerShell** :

```powershell
$body = '{"claim_id":"API-DEMO-001","policy_id":"POL-SYN-AUTO-001","estimated_amount_eur":1850,"incident":{"date":"2026-11-17","type":"collision","description":"Lateral impact while parking."},"attachments":["../sample-claim/damage-left-side.svg","../sample-claim/repair-estimate.txt"]}'
(Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/claims -ContentType 'application/json' -Body $body).decision
```

Réponse observée (extrait de `decision`) : `decision = covered`, `route = automatic`, `fraud_risk = low`,
`eligible_amount_eur = 1550.0`, 9 citations dont `C-01` et `C-05`, `needs_human_review = false`.

## 6. Ce qui manque pour une intégration en production

Ce sont des perspectives, voir `docs/ROADMAP.md` :
* **transport des pièces** : aujourd'hui, des chemins vers des fichiers du dépôt ; en production, un envoi multipart ou
  des URL signées du système documentaire, avec contrôles de taille et de type et neutralisation des SVG actifs ;
* **sécurité** : authentification des appels, limites de débit, journalisation ;
* **persistance** : l'API ne garde rien entre deux appels ; il faudrait l'historique des analyses et l'empreinte
  d'audit de chaque décision ;
* **contrat versionné** : figer le schéma de réponse (`docs/openapi.json`) et versionner les évolutions.
