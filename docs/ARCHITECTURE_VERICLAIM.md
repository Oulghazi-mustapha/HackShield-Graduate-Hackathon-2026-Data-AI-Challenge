# Architecture implémentée — VeriClaim (Softmax)

## 1. Flux

```text
             +--------------------------- orchestrator.py (code, graphe fixe) ---------------------------+
claim.json   |                                                                                            |
claims.json -+-> intake.normalize_claim ----> [form | policy | document | image] agents (ThreadPool) ----+
             |        | IntakeError                     | AgentResult(status, evidences, issues)          |
             |        v                                 v                                                 |
             |   état invalid_input            EvidenceStore.add (Pydantic, id ^ev-[a-z0-9-]+$, unique)   |
             |                                          |                                                 |
             |                consistency.audit(store) -> store.consistency (issues typées + ids)         |
             |                rag.retrieve_into_store    -> ev-clause-c-xx (clause, polarité, score)      |
             |                fraud.aggregate(store)     -> store.fraud (score, signaux cités, evaluable) |
             |                [fraud_model.apply]        -> score GBM calibré (option)                   |
             |                                          |                                                 |
             |    arbiter.propose(store, seuils) --> JSON --> Decision (Pydantic) --> validate_citations  |
             |          ^      rejet + feedback (malformed_output | citation_invalid), retry si transient |
             |          +-----------------------------------------------------------------------------+  |
             |                                          v                                                 |
             |                                letter.draft_letter(decision, store)                       |
             +---------------------------------------------------------------------------------------------+
```

L'auditeur de cohérence s'exécute **avant** le RAG et la fraude (léger écart avec le schéma de référence, qui
le place après) : ses contradictions typées alimentent à la fois la requête RAG « fraude » et les signaux du
score. Elles restent cohérentes car elles sont calculées une seule fois et citées par identifiant.

## 2. Responsabilités et frontières

| module | lit | écrit | ne fait jamais |
|---|---|---|---|
| `intake.py` | fichier dossier, `policies.json` | `NormalizedClaim` (+ `intake_issues`) | décider |
| `agents/form_agent.py` | `NormalizedClaim` (champs formulaire) | `ev-form-*`, anomalies de réception | lire des fichiers joints |
| `agents/policy_agent.py` | police normalisée | `ev-policy-coverage/-deductible/-window` | |
| `agents/document_agent.py` | pièces `pdf` (.txt/.pdf) uniquement | `ev-pdf-estimate-*`, `ev-form-missing-repair-estimate` | lire les images |
| `agents/image_agent.py` | pièces `image` uniquement, via un backend | `ev-image-*` (dommage ou qualité), `ev-form-missing-photos` | lire le devis |
| `consistency.py`, `rag.py`, `fraud.py` | **EvidenceStore** (+ contrat indexé pour le RAG) | blocs `consistency`, `fraud`, `ev-clause-*` | lire une pièce brute |
| `arbiter.py` | **EvidenceStore uniquement** | `Decision` | importer `pathlib`, `intake`, `agents`, appeler `open` |
| `citations.py` | `Decision`, `EvidenceStore`, index des clauses | rapport de validation | |

L'aveuglement de l'arbitre est **vérifié par deux tests** (`tests/test_pipeline.py`) :

1. une analyse statique (AST) du module : aucun import de `pathlib`/`io`/`shutil`/`intake`/`agents`, aucun `open(`/`read_text` ;
2. une exécution dynamique où les pièces brutes sont supprimées du disque **et** `open`, `io.open`, `os.open`,
   `Path.read_text`, `Path.read_bytes` lèvent une exception : l'arbitre décide quand même (CLM-SYN-003 ->
   `fraud_review`, `high`) avec des citations valides.

## 3. Validation des citations (3 niveaux pour les clauses)

* `ev-*` : doit exister dans l'EvidenceStore de **ce** dossier.
* `C-xx` : (1) existe dans l'index du contrat ; (2) a été retrouvée pour ce dossier (`ev-clause-c-xx` présent) ;
  (3) sa polarité est compatible avec la conclusion :
  `covered` ← {covers, amount_rule} ; `not_covered` ← {excludes, covers (condition non remplie)} ;
  `undetermined` ← {requires_review, covers}.
* Une décision doit citer au moins une preuve `ev-*` (une clause seule n'est pas une preuve).

Le taux de « citations qui soutiennent la conclusion » est mesuré en plus (`supporting_rate`) : type de preuve
pertinent pour la conclusion, polarité compatible pour les clauses.

## 4. RAG contractuel

* Découpage sur les titres `## Clause C-xx`, jamais par nombre de caractères ; l'identifiant reste l'ancre de citation.
* Polarité déterministe avec gestion de la négation : les segments « does not … », « n'est pas … » sont retirés
  avant étiquetage. Par exemple, « Missing evidence does not prove fraud; it requires human review » est étiqueté
  `requires_review`, pas `fraud`.
* Avenants : une section `## Avenant A-xx` qui « remplace / supersedes C-xx » marque la clause d'origine comme
  remplacée, et celle-ci n'est plus citable.
* Requêtes construites **par le code** à partir des faits du store (péril, pièce manquante, contradictions, montant),
  BM25 (`rank_bm25`), re-classement qui favorise la polarité attendue par la requête, seuil relatif.
  Option : fusion RRF avec un encodeur dense (`VERICLAIM_USE_DENSE=1`).

## 5. Fraude

Règles (défaut) : `score = 1 − (1 − 0,05) · Π(1 − w_i)`. Chaque signal porte un poids, une explication et les ids
des preuves déclencheuses :

| signal | poids |
|---|---:|
| devis antérieur au sinistre | 0,45 |
| montant déclaré ≥ 2 × devis | 0,40 |
| aucune photo ne montre de dommage alors qu'un devis existe | 0,35 |
| zone du devis ≠ zone photographiée | 0,30 |
| déclaration antérieure au sinistre | 0,30 |
| montant > 1,25 × borne haute de la bande de coût de la gravité observée | 0,25 |
| montant déclaré entre 1,3 et 2 × devis | 0,20 |
| déclaration tardive (> 30 j) | 0,10 |
| sinistre < 30 j après la prise d'effet | 0,10 |

Les seuils `t_low` / `t_review` sont choisis par **minimisation du coût attendu sur le split de validation**,
repondéré à une prévalence de fraude cible de 10 % et sous une contrainte de capacité (au plus 25 % de dossiers en
revue fraude) : voir `eval/train_fraud.py`, `models/thresholds.json` et la section 10 du rapport. Toute contradiction matérielle impose `fraud_review`
indépendamment du score, conformément à C-04.

GBM (option) : LightGBM sur 23 variables extraites de l'EvidenceStore (`fraud.extract_features`), calibration
Platt sur des marges hors-pli (5 plis du train), configuration choisie sur val (log-loss), modèle sauvegardé au
format texte (pas de pickle), appliqué **uniquement dans son domaine d'entraînement** (dossiers évaluables).

## 6. Déterminisme

Tout le chemin par défaut est déterministe : les agents sont des fonctions pures des fichiers, la fusion des
preuves se fait dans un ordre fixe malgré l'exécution parallèle, il n'y a pas de LLM et les graines sont fixées
dans les générateurs et LightGBM (`deterministic=True`). Les parties probabilistes, toutes optionnelles, sont le GBM
calibré, l'arbitre LLM, le NLI zero-shot et l'encodeur dense.
