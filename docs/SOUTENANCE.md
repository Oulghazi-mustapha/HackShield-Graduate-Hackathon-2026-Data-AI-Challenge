# Fiche de soutenance — réponses courtes

## Les 5 questions du dépôt

**1. Quelle partie est déterministe, quelle partie est probabiliste ?**
Tout le chemin par défaut est déterministe : intake, agents (parsing de formulaire, regex sur le devis, géométrie
SVG), auditeur de cohérence, RAG BM25, score de fraude à règles, arbitre, validateur et orchestrateur. Le même
dossier donne toujours la même décision. Les composants probabilistes sont optionnels et désactivés par défaut :
GBM calibré (`VERICLAIM_FRAUD_MODEL=gbm`), arbitre LLM, NLI zero-shot, encodeur dense. Même activés, leur sortie
passe par le même validateur de schéma et de citations, et l'arbitre déterministe sert de repli. Le score à règles
est une **priorité de revue**, pas une probabilité ; seul le GBM est calibré (Platt, mesuré par Brier).

**2. Comment empêchez-vous l'arbitre d'utiliser une pièce brute ?**
Par construction : `arbiter.decide(store, seuils)` ne reçoit qu'un objet `EvidenceStore` validé. Le module
n'importe ni `pathlib`, ni `io`, ni `intake`, ni `agents`, et n'appelle jamais `open`. Deux tests le vérifient :
une analyse statique AST du module, et une exécution où l'on supprime les pièces du disque et où l'on fait lever
`open`, `io.open`, `os.open`, `Path.read_text` et `Path.read_bytes`. L'arbitre décide quand même, correctement.
Même les anomalies de réception (police introuvable) lui parviennent sous forme de preuves `ev-form-intake-issue-*`.

**3. Comment détectez-vous une citation inventée ?**
`citations.validate_citations` vérifie chaque citation : un `ev-*` doit exister dans l'EvidenceStore du dossier.
Une clause `C-xx` doit passer trois niveaux : elle existe dans le contrat, elle a été retrouvée pour ce dossier
(`ev-clause-c-xx`), et sa polarité est compatible avec la conclusion (par exemple, on ne peut pas citer
l'exclusion C-02 pour justifier `covered`). En cas d'échec, l'orchestrateur rejette la sortie, écrit un événement
`citation_invalid` dans la trace avec la liste des citations fautives, et régénère en renvoyant le motif. Après
N échecs, il se replie sur l'arbitre déterministe, puis sur une revue humaine si rien n'est valide. Démonstration :
`python demo.py` (étape 5) et `test_invented_citation_is_rejected_then_regenerated`. Mesure : 0 % de décisions
finales sans citation valide sur toutes les exécutions du banc.

**4. Quels cas vont obligatoirement à un humain ?**
* dossier invalide ou incomplet : date, péril ou police manquants (`invalid_input`) ;
* pièce clé absente ou inexploitable : pas de devis lisible, pas de photo exploitable (C-03), avec un risque
  fraude `unknown` et non `low` ;
* toute contradiction matérielle ou un score au-dessus du seuil de revue (C-04) : `fraud_review`, jamais de refus
  ni d'accusation automatique ;
* risque moyen, police introuvable dans le référentiel, période de validité ou franchise inconnue, confiance
  inférieure à 0,7 ;
* péril non régi par le contrat (vol, bris de glace) ;
* impossibilité de produire une sortie d'arbitrage valide.

Seuls deux types de dossiers sortent en `automatic` : les dossiers couverts, complets, cohérents et à risque
faible, et les exclusions contractuelles nettes (aucune indemnité en jeu).

**5. Qu'avez-vous mesuré, et quelles erreurs restent non mesurées ?**
Nous avons mesuré l'exactitude des décisions et du routage, la précision du routage automatique, le rappel des cas
nécessitant un humain, et le taux de citations valides et pertinentes. Côté fraude : précision, rappel, F1, matrice
de confusion, distribution des scores, AUC, Brier, calibration et coût attendu, pour les règles et pour le GBM.
Côté extraction : exact match champ par champ. Côté image : exactitude de la vue, de la zone et de la gravité, et
détection `low_quality`. Côté exploitation : latence moyenne et p95, taux d'échec par agent, erreurs de schéma,
sorties régénérées, coût par dossier. Les comportements en panne sont couverts par 18 perturbations. Les splits
sont séparés : seuils réglés sur val, test et contrôle décalé jamais utilisés.
Restent non mesurés : les vraies photos et les PDF scannés, la fraude organisée entre dossiers, la dérive dans le
temps, la qualité rédactionnelle des lettres, et l'accord avec de vrais gestionnaires. Comme les labels générés
découlent de scénarios écrits en connaissant le contrat, une partie des scores mesure la cohérence interne et non
la généralisation : nous le disons dans le rapport.

## Questions probables en plus

**Pourquoi CLM-SYN-004 n'est-il pas en revue fraude alors que son score brut vaut 0,58 ?**
L'exclusion se juge avant la fraude : la garantie ne couvre pas une panne mécanique (C-02), donc aucune indemnité
n'est en jeu. Une enquête coûterait sans rien protéger. Les signaux viennent d'ailleurs du devis de carrosserie que
le dataset réutilise pour tous les cas. Ils restent visibles dans l'EvidenceStore et dans l'explication.

**Pourquoi garder les règles par défaut alors que le GBM gagne sur le test ?**
Sur le jeu de contrôle à distribution décalée, que nous n'avons jamais utilisé pour régler quoi que ce soit, les
règles ont un meilleur F1 et un meilleur Brier, et le GBM produit plus de faux positifs. Les règles sont aussi
explicables signal par signal, avec des ids de preuves. Le GBM reste disponible en option et garde les signaux des
règles comme explication.

**Pourquoi des seuils si bas (t_review = 0,15) ?**
Ils ne sont pas fixés à la main : ils minimisent le coût attendu sur val, avec des hypothèses documentées (une
fraude payée coûte bien plus cher qu'une revue). Avec les seuils par défaut 0,25/0,50, le rappel sur le test tombe
à 0,71 et le coût attendu est plus élevé (voir `results/fraud_model.json`). C'est un choix métier assumé : plus de
revues, moins de fraudes payées.

**Que se passe-t-il avec une photo floue, une limite de débit, une sortie mal formée ?**
Ce sont trois pannes, avec trois réponses. Photo floue : `low_quality`, pas de retry, revue humaine (C-03).
Limite de débit : retry borné avec backoff, sans perdre de tentative de régénération. Sortie mal formée : rejet,
puis régénération avec l'erreur de schéma, puis repli déterministe. Aucune ne tue le run.

**Pourquoi le dossier de démo (CLM-DEMO-001) n'est-il pas automatique ?**
Il référence POL-SYN-001, absente du référentiel. On se rabat sur la police en ligne et on le signale, mais on ne
paie pas automatiquement sur une police non vérifiée dont la période de validité est inconnue. La décision est
donc `covered` (1550 EUR proposés) avec validation humaine.
