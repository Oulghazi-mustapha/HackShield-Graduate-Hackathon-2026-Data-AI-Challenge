# Perspectives — de VeriClaim (livré) à une application de gestion de sinistres

VeriClaim couvre les 8 exigences de l'email AXA (voir `docs/CONFORMITE.md`). Un cahier des charges produit, rédigé
pendant le hackathon, décrit une application plus large : import de dossiers, persistance, revue humaine outillée,
API complète et front applicatif. Ces éléments **ne figurent dans aucune des 8 exigences** et nous ne les avons
délibérément pas réalisés : ils ne rapportent aucun point et auraient mis en risque une livraison stable. Ils
constituent nos perspectives. Le projet garde son nom : **VeriClaim**, équipe Softmax.

Tailles indicatives : **S** = quelques heures, **M** = quelques jours, **L** = plusieurs semaines (estimations
qualitatives, pas des mesures).

## Ce qui existe déjà et sur quoi s'appuyer

Pipeline déterministe, EvidenceStore typé, RAG par clause, score de fraude explicable, arbitre aveugle, validateur de
citations, 5 états d'erreur, banc d'évaluation, portail de revue statique (graphe des preuves, jauge, vue Dommages
3D/2D liée aux preuves), API FastAPI minimale (`/health`, `/cases`, `/cases/{id}`, `/claims`), détection de doublons
par empreinte avec registre JSON optionnel.

## Feuille de route

<!-- roadmap-table: lu par report/build_report.py (section 13) -->
| Élément | Ce qu'il apporterait | Ce qu'il coûterait | Taille |
|---|---|---|---|
| Téléversement des pièces et persistance (base SQLite, stockage local, versions). Déjà livré : onglet « Analyser un dossier » du portail, connecté à l'API, sans persistance, qui compose un dossier à partir des pièces disponibles sur le serveur | Un gestionnaire dépose ses propres fichiers ; historique append-only des analyses ; registre de doublons durable ; réanalyse quand une pièce arrive | Modèle de données (dossier, pièce, preuve, analyse, décision, action de revue) ; contrôles d'upload (taille, types, SVG actifs neutralisés, traversée de chemins) ; tests d'intégration | M |
| Cycle de vie de l'analyse (reçu, en attente, en cours, terminé, échec) et mode automatique optionnel | Le gestionnaire décide quand lancer ; un échec reste visible et relançable sans bloquer les autres dossiers | File de tâches, verrou contre deux analyses simultanées du même dossier, reprise après incident | M |
| Actions de revue journalisées (demander des pièces, transmettre au service fraude, confirmer ou corriger la couverture avec note obligatoire) | Boucle humaine réelle ; recommandation de l'IA et décision humaine conservées séparément ; ces décisions deviendraient des labels pour recalibrer seuils et poids | Authentification et rôles minimaux, journal inviolable, ergonomie de saisie ; traitement de données personnelles à encadrer si dossiers réels | M |
| API étendue (`/api/claims`, `/analyze`, `/runs`, `/review`, `/metrics`, `/evaluation/run`) | Intégration au système de gestion des sinistres existant ; évaluation relançable à la demande | Contrats JSON versionnés, erreurs structurées, authentification, limites de débit, documentation | S à M |
| Application front React + TypeScript (graphe de preuves interactif, métriques) | Front maintenable et testable par composants, accessibilité soignée, états de chargement et d'erreur | Réécriture du portail statique, chaîne de build Node, tests front ; perte du fonctionnement en simple fichier hors ligne (il faudrait servir l'application par l'API) | L |
| Photos et documents réels (modèle de vision entraîné derrière la frontière EvidenceStore, OCR des PDF scannés) | Mesures sur de vraies pièces et non plus sur la grammaire SVG du kit | Jeu de données sous licence compatible, annotation, GPU, évaluation dédiée ; la frontière EvidenceStore évite de modifier le reste de la chaîne | L |
| Contrat complet avec avenants et renvois | Éprouver la recherche de clauses, la polarité et la neutralisation d'une clause par un avenant | Corpus contractuel réel, jeu de questions étiquetées, mesure du rappel de recherche | M |
| Doublons perceptuels (photo recadrée ou recompressée) | Détecte la réutilisation d'une photo modifiée, pas seulement les copies exactes | Hachage perceptuel, seuil de similarité à calibrer, faux positifs à mesurer | S |
| Simulation « what-if » sur une copie du dossier | Montrer quelle pièce ou quelle date ferait changer la décision, en complément de l'ablation actuelle | Copie isolée du dossier, interface d'édition, garde-fous pour ne jamais toucher l'original | M |
| Assistant conversationnel limité aux preuves du dossier, avec citations | Questions en langage naturel sur un dossier, chaque réponse étant validée par le même validateur de citations | LLM local ou API (coût, latence), garde-fous contre l'injection, évaluation de la fidélité des réponses | M |
<!-- /roadmap-table -->

## Ce qui ne changera pas

Le code décide des étapes, l'arbitre ne voit que des preuves typées, chaque affirmation est citée et validée, un signal
de fraude n'est jamais une preuve, et l'absence d'information n'est jamais présentée comme une vérification : un risque
non évaluable reste `unknown`, une pièce dont l'agent image n'affirme rien reste « non observée ».
