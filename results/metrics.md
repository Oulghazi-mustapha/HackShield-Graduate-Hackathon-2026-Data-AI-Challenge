# VeriClaim - resultats du banc d'evaluation

Genere par `python eval/run_eval.py` (aucun chiffre saisi a la main).

## 4 cas fournis

| cas | decision | route | risque | score | eligible | citations | attendu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CLM-SYN-001 | covered | automatic | low | 0.05 | 1550.0 | ev-form-incident-date ev-form-incident-type ev-pdf-estimate-amount ev-policy-coverage ev-policy-deductible ev-policy-window ev-image-left-side-damage C-01 C-05 | covered/automatic/low |
| CLM-SYN-002 | undetermined | human_review | unknown | 0.05 | None | ev-form-missing-repair-estimate ev-form-incident-type ev-image-front-bumper-clear C-03 | undetermined/human_review/unknown |
| CLM-SYN-003 | undetermined | fraud_review | high | 0.7649 | None | ev-form-incident-date ev-form-incident-type ev-policy-coverage ev-pdf-estimate-amount ev-image-left-side-damage ev-pdf-estimate-date ev-form-declared-amount C-01 C-04 | undetermined/fraud_review/high |
| CLM-SYN-004 | not_covered | automatic | low | 0.582 | None | ev-form-incident-date ev-form-incident-type ev-policy-coverage C-02 | not_covered/automatic/low |

Tous conformes : **True**

## Decision et routage

| metrique | test (n=120) | controle (n=200) |
| --- | --- | --- |
| decision_accuracy | 0.9333 | 0.91 |
| route_accuracy | 0.9333 | 0.895 |
| joint_accuracy | 0.9333 | 0.895 |
| automatic_route_precision | 0.9344 | 0.9375 |
| review_route_precision | 0.9831 | 0.8833 |
| review_recall_cases_needing_human | 0.9355 | 0.955 |
| fraud_review_recall | 0.8158 | 0.9 |
| human_or_fraud_review_rate | 0.4917 | 0.6 |
| abstention_rate_undetermined | 0.4417 | 0.535 |
| decisions_without_valid_citation_rate | 0.0 | 0.0 |
| required_clause_citation_recall | 0.9245 | 0.8473 |
| eligible_amount_exact_match | 42/42 | 59/59 |

## Fraude (systeme complet, positif = route fraud_review)

| metrique | test | controle |
| --- | --- | --- |
| n | 103 | 175 |
| n_fraud | 38 | 70 |
| tp | 31 | 63 |
| fp | 1 | 11 |
| fn | 7 | 7 |
| tn | 64 | 94 |
| precision | 0.9688 | 0.8514 |
| recall | 0.8158 | 0.9 |
| f1 | 0.8857 | 0.875 |
| fraud_review_share_all_claims | 0.2667 | 0.37 |
| fraud_review_share_at_10pct_prevalence | 0.0954 | 0.1843 |
| fraud_risk_unknown_when_label_undefined | 17/17 | 25/25 |
| score_quantiles_honest | [0.05, 0.05, 0.145] | [0.05, 0.05, 0.287] |
| score_quantiles_fraud | [0.212, 0.383, 0.573] | [0.283, 0.383, 0.573] |

## Modele entraine (GBM) vs regles explicables (population evaluable)

Seuils choisis sur VAL par cout attendu : regles {'t_low': 0.15, 't_review': 0.25, 'val_expected_cost': 58.093, 'val_fraud_review_rate': 0.1447}, GBM {'t_low': 0.125, 't_review': 0.525, 'val_expected_cost': 33.833, 'val_fraud_review_rate': 0.1121}.

| jeu | systeme | precision | rappel | F1 | ROC-AUC | Brier | cout EUR/dossier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test | rules_default_thresholds | 1.0 | 0.7105 | 0.8308 | 0.9498 | 0.0629 | 278.15 |
| test | rules_tuned | 0.9688 | 0.8158 | 0.8857 | 0.9498 | 0.0629 | 200.74 |
| test | gbm_tuned | 1.0 | 0.8684 | 0.9296 | 0.989 | 0.0458 | 132.47 |
| control | rules_default_thresholds | 1.0 | 0.5857 | 0.7387 | 0.9279 | 0.1004 | 319.07 |
| control | rules_tuned | 0.8514 | 0.9 | 0.875 | 0.9279 | 0.1004 | 178.43 |
| control | gbm_tuned | 0.7927 | 0.9286 | 0.8553 | 0.9308 | 0.1235 | 164.0 |

## Extraction (exact match vs verite terrain)

| champ | test | controle |
| --- | --- | --- |
| declared_amount | 120/120 (100.0%) | 200/200 (100.0%) |
| estimate_amount | 110/110 (100.0%) | 185/185 (100.0%) |
| estimate_date | 110/110 (100.0%) | 185/185 (100.0%) |
| estimate_zones | 110/110 (100.0%) | 185/185 (100.0%) |
| image_severity | 90/103 (87.4%) | 154/174 (88.5%) |
| image_zone | 103/103 (100.0%) | 174/174 (100.0%) |
| incident_date | 120/120 (100.0%) | 200/200 (100.0%) |
| peril | 120/120 (100.0%) | 200/200 (100.0%) |
| estimate_amount_and_date_by_template | {'T1': '53/53', 'T2': '28/28', 'T3': '29/29'} | {'T4': '185/185'} |

## Contrefactuels (ablation leave-one-out)

| metrique | 4 cas | test | controle |
| --- | --- | --- | --- |
| effective_support_rate_all | 0.6923 | 0.7898 | 0.7593 |
| effective_support_rate_automatic | 1.0 | 1.0 | 1.0 |
| effective_support_rate_review_routes | 0.3846 | 0.5365 | 0.5818 |
| decisions_with_decisive_uncited_evidence | 0 | 0 | 0 |

leave-one-out: a citation is effective if removing it alone changes (decision, route, eligible amount, fraud risk). On review routes, removing evidence can only push further towards review, and independent contradictions are individually redundant: a low rate there means robustness, not unsupported citations.

## Detection de doublons (4 cas fournis, ordre du fichier, historique partage)

| cas | doublons | decision |
| --- | --- | --- |
| CLM-SYN-001 | - | covered/automatic |
| CLM-SYN-002 | - | undetermined/human_review |
| CLM-SYN-003 | damage-left-side.svg (deja vu dans CLM-SYN-001); repair-estimate.txt (deja vu dans CLM-SYN-001) | undetermined/fraud_review |
| CLM-SYN-004 | repair-estimate.txt (deja vu dans CLM-SYN-001, CLM-SYN-003) | not_covered/automatic |

## Agent image (variantes SVG generees)

vue 1.0, zone 0.9718, gravite 0.8789 (a une classe pres 1.0), low_quality P=1.0 R=1.0 sur 400 variantes.

## Perturbations / cas degrades

114 executions, taux de conformite 1.0

| perturbation | famille | n | conformes | issue typique | etats | regenerations |
| --- | --- | --- | --- | --- | --- | --- |
| amount_non_numeric | amount_corruption | 6 | 6 | covered/automatic | extraction_failed | 0 |
| blank_image | unreadable_file | 6 | 6 | undetermined/human_review | low_quality needs_human_review | 0 |
| blur_image | unreadable_file | 6 | 6 | undetermined/human_review | low_quality needs_human_review | 0 |
| corrupt_estimate_file | unreadable_file | 6 | 6 | undetermined/human_review | extraction_failed needs_human_review | 0 |
| drop_estimate | missing_piece | 6 | 6 | undetermined/human_review | needs_human_review | 0 |
| drop_photos | missing_piece | 6 | 6 | undetermined/human_review | needs_human_review | 0 |
| estimate_predates_incident | date_shift | 6 | 6 | undetermined/fraud_review | needs_human_review | 0 |
| estimate_zone_contradiction | contradiction | 6 | 6 | undetermined/fraud_review | needs_human_review | 0 |
| hallucinated_citation | invalid_output | 6 | 6 | covered/automatic | citation_invalid | 6 |
| incident_outside_policy_window | date_shift | 6 | 6 | not_covered/automatic |  | 0 |
| inflate_declared_amount | amount_corruption | 6 | 6 | undetermined/fraud_review | needs_human_review | 0 |
| malformed_arbiter_output | invalid_output | 6 | 6 | covered/automatic |  | 6 |
| missing_claim_id | invalid_input | 6 | 6 | undetermined/human_review | invalid_input needs_human_review | 0 |
| prompt_injection | prompt_injection | 6 | 6 | covered/automatic |  | 0 |
| rate_limited_arbiter | transient | 6 | 6 | covered/automatic |  | 6 |
| rate_limited_vision | transient | 6 | 6 | covered/automatic |  | 0 |
| shift_incident_date_late | date_shift | 6 | 6 | undetermined/fraud_review | needs_human_review | 0 |
| unsupported_attachment | invalid_input | 6 | 6 | covered/automatic | invalid_input | 0 |
| vision_model_unavailable | model_unavailable | 6 | 6 | undetermined/human_review | extraction_failed needs_human_review | 0 |

## Exploitation (toutes executions)

latence moyenne 3.17 ms, p50 2.72 ms, p95 6.64 ms, max 13.39 ms ; erreurs de schema EvidenceStore : 0 ; sorties regenerees : 18 ; citations inventees rejetees : 6 ; sorties malformees rejetees : 6.

Cout par dossier (chemin par defaut hors ligne) : API 0.0 EUR, calcul 4e-08 EUR (0.05 EUR per vCPU-hour). Si l'arbitre LLM optionnel etait active : ~2007 tokens, ~0.00602 EUR (3.0 EUR per 1M tokens, tokens ~= len(EvidenceStore JSON)/4 + 400).

| agent | taux non-ok |
| --- | --- |
| document_agent | 6/433 (1.4%) |
| form_agent | 6/433 (1.4%) |
| image_agent | 29/433 (6.7%) |
| policy_agent | 12/433 (2.8%) |

## Honnetete statistique

Labels of generated claims are true by construction but the scenarios were written knowing the contract rules the system applies: high agreement on rule-shaped scenarios measures internal consistency, not generalisation. The subtle-fraud / noisy-honest scenarios, the overlapping image severity ranges and the shifted control set are the informative parts.
