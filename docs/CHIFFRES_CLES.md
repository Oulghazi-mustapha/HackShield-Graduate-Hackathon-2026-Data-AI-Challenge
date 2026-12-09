# Chiffres clés — source unique des chiffres affichés en soutenance

Les diapositives (`slides/`) n'affichent **que** les valeurs de ce tableau. `slides/build_slides.py` relit chaque
valeur brute dans sa source et refuse de construire les diapositives si une valeur ne correspond pas, ou si une
diapositive utilise une clé absente d'ici.

Format de la colonne source : `fichier#chemin.dans.le.json` (vérifié automatiquement), ou `code:` / `doc:` pour les
dénombrements tirés du code ou d'une sortie enregistrée (vérifiés par le script quand c'est possible).
Toutes les valeurs proviennent de l'exécution du banc du 2026-12-09 (`eval/run_eval.py`, `eval/train_fraud.py`).

| clé | valeur affichée | valeur brute | source |
|---|---|---|---|
| `cas_fournis_conformes` | 4/4 | 4 | `results/metrics.json#official4.n` (avec `official4.all_match` = true) |
| `citations_invalides` | 0 % | 0.0 | `results/metrics.json#control.decision.decisions_without_valid_citation_rate` (identique sur `test`) |
| `perturbations_conformes` | 114/114 | 114 | `results/metrics.json#perturbations.n_runs` (avec `perturbations.pass_rate` = 1.0) |
| `exactitude_controle` | 0,895 | 0.895 | `results/metrics.json#control.decision.joint_accuracy` |
| `exactitude_test` | 0,933 | 0.9333 | `results/metrics.json#test.decision.joint_accuracy` |
| `f1_regles_controle` | 0,875 | 0.875 | `results/fraud_model.json#eval.control.rules_tuned.f1` |
| `f1_gbm_controle` | 0,855 | 0.8553 | `results/fraud_model.json#eval.control.gbm_tuned.f1` |
| `latence_p95` | 6,6 ms | 6.64 | `results/metrics.json#all_runs_ops.latency_ms_p95` |
| `cout_api` | 0 EUR | 0.0 | `results/metrics.json#all_runs_ops.cost_eur_per_claim_default_offline.api_cost` |
| `t_review` | 0,25 | 0.25 | `models/thresholds.json#rules.t_review` |
| `capacite_revue_fraude` | 25 % | 0.25 | `results/fraud_model.json#threshold_policy.max_fraud_review_rate` |
| `prevalence_cible` | 10 % | 0.1 | `results/fraud_model.json#threshold_policy.target_prevalence` |
| `support_effectif_auto` | 100 % | 1.0 | `results/metrics.json#counterfactual.control.effective_support_rate_automatic` (identique sur `test`) |
| `fuite_auto_test` | 6,5 % | 0.9355 | `results/metrics.json#test.decision.review_recall_cases_needing_human` (fuite = 1 − rappel) |
| `fuite_auto_controle` | 4,5 % | 0.955 | `results/metrics.json#control.decision.review_recall_cases_needing_human` (fuite = 1 − rappel) |
| `gravite_image_controle` | 88,5 % | 154/174 (88.5%) | `results/metrics.json#control.extraction.image_severity` |
| `etats_erreur` | 5 | 5 | `code:vericlaim.models.ErrorState` (nombre de membres) |
| `specialistes` | 4 | 4 | `code:vericlaim.orchestrator.Orchestrator._specialists` (formulaire, police, document, image) |
| `clauses_contrat` | 5 | 5 | `code:vericlaim.rag.ContractIndex.citable` (clauses du contrat synthétique) |
| `montant_injecte` | 9800 EUR | 9800 | `code:vericlaim.perturb.INJECTION_LINE` (montant écrit dans la ligne d'attaque) |
| `montant_lu` | 1850 EUR | 1850 | `doc:docs/demo_backup/03_moment_injection.txt` (« montant lu dans le devis : 1850 EUR ») |
| `edition` | 2026 | 2026 | `doc:README.md` (nom officiel de l'événement : HackShield Graduate Hackathon 2026) |
| `auto_flux_propre_test` | 87,7 % | 0.8769 | `results/flow_metrics.json#test.clean_flow.automatic_rate` (dossiers honnêtes et complets, 57/65) |
| `auto_flux_propre_controle` | 71,4 % | 0.7143 | `results/flow_metrics.json#control.clean_flow.automatic_rate` (75/105) |
| `revue_banc_test` | 49,2 % | 0.4917 | `results/metrics.json#test.decision.human_or_fraud_review_rate` (banc complet, volontairement adversarial) |

Arrondis : les proportions sont affichées à 3 décimales (F1, exactitude) ou en pourcentage à une décimale ; la
fuite vers l'automatique est `1 − rappel des cas nécessitant un humain`.
