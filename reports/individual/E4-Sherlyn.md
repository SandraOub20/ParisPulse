# Journal individuel - SHERLYN

## Entrée datée

### Date et journée : 14/11/2026
- Question ou objectif personnel : Définir ce que l'équipe E4 doit récupérer des autres équipes et pourquoi, et organiser le travail dans l'équipe.

- Travail réalisé et outils utilisés : 
Découpage du travail d'E4 (vérifier les fichiers d'entrée et créer cases.csv, coder les mesures d'erreur, faire des graphiques pour comprendre les résultats, et préparer les exports pour E2, E3 et E5). Remplissage de la partie protocole de project.yaml dans la config avec les dates choisies ensemble. Rédaction d'un premier brouillon des formats de fichiers CSV partagés.

- Expérience ou contrôle effectué : Comparaison de la première liste de colonnes de la réunion avec les formats CSV partagés et les règles du projet.
 
- Résultat et analyse critique : Il faut comparer les méthodes sur les mêmes dates et les mêmes cas. E4 doit juger séparément les compteurs déjà connus (known_site) et les nouveaux compteurs (new_site). 

- Décision ou adaptation :
    * Coordonner les quatre parties d'E4 avant de demander des fichiers à E2 et E3.
    * Faire cases.csv en priorité pour qu'E2 et E3 puissent commencer leur travail.
    
- Partenaire, retour reçu et usage vérifié : Échange avec des personnes d'E1, E2, E3 et E5 pour se mettre d'accord sur les formats CSV.

- Prochaine étape : Attendre et récupérer le premier jeu de données traité d'E1, et préparer le code pour lire les fichiers d'E1 et créer cases.csv.



### Date et journée : 15/11/2026
- Question ou objectif personnel : Trouver où et comment récupérer les fichiers nécessaires à E4, et faire une liste de vérifications qualité pour E1, E2 et E3.

- Travail réalisé et outils utilisés :
Rédaction d'une liste de contrôles pour les fichiers reçus : une pour les vraies données d'E1 (empreintes SHA-256, données fiables pour le score, rôles des compteurs stables) et une pour les prévisions d'E2 et E3 (bon format, 24 heures qui se suivent, respect des dates, etc).

- Expérience ou contrôle effectué : Classement de chaque vérification selon les règles du sujet sur la comparaison juste, l'ordre du temps et les données manquantes.
 
- Résultat et analyse critique : Selon le sujet, un cas sans prévision valide sur 24 heures ne doit pas disparaître sans le dire : sinon, on fausse le score en baissant artificiellement l'erreur moyenne sur les jours difficiles.
- Décision ou adaptation : Il faut noter et vérifier snapshot_id et protocol_id sur chaque fichier pour la reproductibilité. Vérifier strictement les dates (fit_cutoff <= origin, et aucune prévision sur le test avec un modèle entraîné après test_start).
 



### Date et journée : 16/11/2026
- Question ou objectif personnel : Coder et tester les vérifications d'entrée et la création des cas attendus dans notebooks/notebook_E4.ipynb sans attendre les prévisions des autres équipes.

- Travail réalisé et outils utilisés : Premier brouillon de code dans un notebook pour regrouper les vérifications et la création des cas, et vérification des règles avec les membres d'E4.

- Versions et liens vers les fichiers/résultats : notebooks/notebook_E4.ipynb

- Partenaire, retour reçu et usage vérifié : Accord dans l'équipe E4 sur les colonnes et les indicateurs vrai/faux de validité.

- Prochaine étape : Attendre les fichiers d'E1 pour pouvoir tester réellement. 




### Date et journée : 17/11/2026
- Question ou objectif personnel : Vérifier le premier vrai envoi de données d'E1 (proto-v0) dans notebooks/notebook_E4.ipynb et regarder la période couverte.

- Travail réalisé et outils utilisés : Nettoyage et mise à jour du notebook, chargement des fichiers d'E1 pour vérifier le format, la période, les infos des compteurs, etc.

- Expérience ou contrôle effectué : Vérification des dates de début et de fin, des rôles des compteurs et des marqueurs de valeurs manquantes.

- Versions et liens vers les fichiers/résultats : notebooks/notebook_E4.ipynb ; data/evaluation/proto-v0/cases.csv

- Résultat et analyse critique : 
proto-v0 ne couvre qu'un an. Le découpage dans le temps a donc été choisi en fonction de cela. Proposition faite à E1 d'ajouter une colonne label pour les noms dans context.csv plutôt que d'avoir beaucoup de lignes vides. 

- Décision ou adaptation : Utiliser cette version d'un an pour tester les contrôles et créer proto-v0/cases.csv dans notebook_E4.ipynb, tout en prévoyant de changer les dates du protocole quand E1 enverra plus d'historique. 

- Partenaire, retour reçu et usage vérifié : 
Avec E1 : proposition d'ajouter label dans context.csv pour faciliter les jointures calendrier et besoin de plus d'historique. Avec E5 : récupération de leurs besoins pour scores.csv et coverage.csv afin d'afficher les résultats dans l'application.
 


### Date et journée : 18/11/2026
- Question ou objectif personnel : Lancer les vérifications et créer cases.csv pour proto-v0 dans notebooks/notebook_E4.ipynb sur les données d'un an d'E1.

- Travail réalisé et outils utilisés : Exécution de l'exploration, des contrôles et de la création des cas attendus directement dans notebooks/notebook_E4.ipynb sur proto-v0 pour obtenir un premier cases.csv.

- Expérience ou contrôle effectué : Vérification sur les vraies données proto-v0 qu'il n'y a pas de case_id en double, qu'aucun compteur d'entraînement (S_train) ne se retrouve dans les nouveaux sites réservés (dev_new, test_new), et que les 24 heures cibles existent dans counts.csv pour chaque point de départ.

- Versions et liens vers les fichiers/résultats : notebooks/notebook_E4.ipynb ; data/evaluation/proto-v0/cases.csv

- Résultat et analyse critique : Les vérifications et la création de proto-v0/cases.csv ont bien marché dans le notebook, ce qui montre que la logique tient la route. Par contre, tout garder dans un notebook rend le code fragile quand les données changent et peu pratique pour que l'équipe le lance en ligne de commande.

- Décision ou adaptation : Garder proto-v0/cases.csv comme brouillon pour les premiers tests, et transformer tout le code du notebook en vrais scripts Python indépendants (src/eval/protocol.py et src/eval/checks/) dès qu'E1 envoie la nouvelle version.

- Partenaire, retour reçu et usage vérifié : 
Partage de proto-v0/cases.csv dans E4 (et d'autres équipes qui l'ont besoin) pour valider la structure avant de passer à proto-v1.

- Prochaine étape : Intégrer les nouvelles données d'E1 et transformer le contenu de notebooks/notebook_E4.ipynb en scripts Python propres.




### Date et journée : 19/11/2026
- Question ou objectif personnel : Intégrer les nouvelles données d'E1 (dates proto-v1) et transformer le code du notebook en scripts Python réutilisables (src/eval/protocol.py, check_e1.py, check_forecasts.py).

- Travail réalisé et outils utilisés : Sortie complète de notebooks/notebook_E4.ipynb avec l'écriture de src/eval/protocol.py (dont check_cases() et la création automatique de cases_manifest.json) et la mise au propre de src/eval/checks/check_e1.py et src/eval/checks/check_forecasts.py, plus la mise à jour de config/project.yaml avec les dates proto-v1.

- Expérience ou contrôle effectué : Vérification que le nouveau script protocol.py donne le même résultat que le notebook, et lecture dynamique des groupes de sites depuis selection_summary.json et inventory_quality.csv d'E1 au lieu de les écrire en dur.

- Versions et liens vers les fichiers/résultats : src/eval/protocol.py, src/eval/checks/check_e1.py, src/eval/checks/check_forecasts.py, config/project.yaml.

- Résultat et analyse critique : Passer du notebook à des scripts évite les manipulations manuelles et garantit des résultats reproductibles. Lire les fichiers JSON/CSV d'E1 évite aussi de rater un changement de rôle de compteur entre deux versions de données.

- Décision ou adaptation : Arrêter d'utiliser le notebook pour générer les fichiers ; imposer de lancer check_e1.py puis protocol.py pour proto-v1 et la suite.

- Partenaire, retour reçu et usage vérifié : Relecture du code dans E4 avant de le lancer sur les données proto-v1 d'E1.

- Prochaine étape : Lancer check_e1.py et protocol.py sur proto-v1, vérifier cases.csv, et l'envoyer à E2 et E3.



### Date et journée : 20/11/2026
- Question ou objectif personnel : Tester les nouveaux scripts sur proto-v1, créer proto-v1/cases.csv, lancer tous les contrôles et envoyer cases.csv à E2 et E3.

- Travail réalisé et outils utilisés : Lancement de src/eval/checks/check_e1.py et src/eval/protocol.py sur le nouveau jeu de données pour créer data/evaluation/proto-v1/cases.csv, puis passage de toutes les vérifications avant l'envoi à E2 et E3.

- Expérience ou contrôle effectué : Passage de check_e1.py (vérification du manifeste SHA-256, des doublons (counter_id, timestamp), des lignes évaluables non reconstruites et des changements de rôles par rapport à proto-v0) et des 5 règles de check_cases() (pas de case_id en double, pas de site_group_id vide, un seul rôle par groupe, séparation claire de S_train, et respect des dates limites).
 
- Résultat et analyse critique :
check_e1.py --old a repéré que 15 compteurs ont changé de rôle entre proto-v0 et proto-v1 (4 sites passés de dev_new à test_new). Comme protocol.py lit selection_summary.json, cases.csv s'est mis à jour automatiquement. Repérage aussi de 366 cas (les 22/08, 04/10 et 25/10) sans aucune heure mesurée dans counts.csv : on ne peut pas calculer l'erreur sur ces heures, mais on garde les cas dans cases.csv au lieu de les supprimer.

- Décision ou adaptation : Figer proto-v1/cases.csv comme référence officielle pour les expériences sur sites connus et nouveaux sites.

- Partenaire, retour reçu et usage vérifié : Envoi de proto-v1/cases.csv validé à E2 et E3 pour qu'ils génèrent leurs prévisions alignées sur les bonnes dates.

- Prochaine étape : Lancer check_forecasts.py sur les premiers fichiers proto-v1 d'E2 et E3 et relire les scripts avec E4.

### Date et journée : 21/11/2026
- Question ou objectif personnel : Vérifier les anciens brouillons de prévisions d'E2 (proto-v0) avec check_forecasts.py et ranger le code d'entrée/protocole sur Git.

- Travail réalisé et outils utilisés : Lancement de src/eval/checks/check_forecasts.py sur les premiers fichiers .pred.csv d'E2, correction de petits bugs sur les chemins en ligne de commande et l'affichage des statuts, puis relecture en équipe avant de pousser protocol.py, check_e1.py et check_forecasts.py sur Git.

- Expérience ou contrôle effectué : Vérification des colonnes attendues, de l'unicité de (case_id, method_run_id, horizon), des 24 heures UTC qui se suivent à partir de origin, des prévisions positives ou nulles, de fit_cutoff <= origin, et de la cohérence de snapshot_id et protocol_id.

- Versions et liens vers les fichiers/résultats : src/eval/checks/check_forecasts.py

- Résultat et analyse critique : check_forecasts.py a confirmé que les fichiers d'E2 collaient bien à proto-v0/cases.csv, sans décalage d'heure ni fuite dans le temps.

- Décision ou adaptation : Faire de check_forecasts.py un passage obligé avant de lancer le calcul des scores sur les fichiers des autres équipes.

- Partenaire, retour reçu et usage vérifié : Validation du format et de l'alignement avec E2 sur leur premier envoi proto-v0.



### Date et journée : 23/11/2026
- Question ou objectif personnel : Relire les scripts de calcul de scores et de backtest écrits par l'équipe (metrics.py et backtest.py) pour vérifier qu'ils respectent le sujet, et tester sur les données d'E3 (proto-v1).

- Travail réalisé et outils utilisés : Relecture complète de src/eval/metrics.py et src/eval/backtest.py, passage de check_forecasts.py sur le Chronos-2 d'E3, et test complet de calcul des scores.

- Expérience ou contrôle effectué : Recalcul des mesures à part et vérification du respect du protocole (séparation par horizon/budget, unicité de support_id par cas sur les nouveaux sites dans check_forecasts.py, et comparaison sur les cas complets communs).

- Versions et liens vers les fichiers/résultats : data/evaluation/proto-v1

- Résultat et analyse critique : La relecture des premières versions de metrics.py et backtest.py a montré plusieurs écarts par rapport aux règles du sujet, corrigés directement dans les deux fichiers. Côté E3, check_forecasts.py a signalé 5 cas vides : après vérification, leur fenêtre d'observation tombait un jour de panne générale des capteurs.





### Date et journée : 24/11/2026
- Question ou objectif personnel : Relire tous les scripts finaux de l'équipe, regrouper le code et vérifier le respect des accords entre équipes avant de fusionner dans dev. 

- Travail réalisé et outils utilisés : Regroupement de src/eval/metrics.py, src/eval/backtest.py et src/eval/checks/ (check_evals.py, check_forecasts.py, check_e1.py), et nettoyage du code avant fusion dans dev.

- Expérience ou contrôle effectué :  Vérification que make_error() masque bien les vraies valeurs (y_true) quand E1 a reconstruit la donnée, vérification de l'export scores_by_counter.csv, et exécution de check_evals.py.
  
- Résultat et analyse critique : check_evals.py a passé sans erreur (ERROR: 0). On ne juge jamais un modèle sur des heures reconstruites par E1, même s'il a prédit les 24h.

- Décision ou adaptation : Fusion du code nettoyé dans dev pour figer le moteur d'évaluation pour proto-v1, en incluant aussi les fichiers d'évaluation d'E3.
 
- Prochaine étape : Attendre les fichiers d'E2 sur proto-v1 pour lancer les scripts et fusionner aussi dans dev.



### Date et journée : 25/11/2026
- Question ou objectif personnel : Lancer l'évaluation officielle proto-v1 sur les 6 méthodes d'E2 (EXP-E2, jalons B11–B12/B14), analyser les chiffres et envoyer les résultats aux autres équipes.

- Travail réalisé et outils utilisés : Validation des fichiers proto-v1 d'E2 (e2-hgb-ctx, 3 graines MLP, e2-reference-measured, e2-reference_profile-measured) avec check_forecasts.py, exécution de src/eval/backtest.py et check_evals.py, analyse des résultats.

- Expérience ou contrôle effectué : Vérification sur les 6 014 cas attendus (compteurs connus, soit 36 084 lignes dans coverage.csv).
  
- Résultat et analyse critique : Les modèles entraînés (erreur moyenne mae_macro entre 22,23 et 22,59, RMSE entre 47,05 et 49,06, biais proche de zéro) font nettement mieux que les deux références (reference à 29,75 et reference_profile à 27,01 avec +8,47 de biais). Côté stats, on a vu un MAPE supérieur à 100 % alors que le MAE est sous 23 vélos/h, la nuit, quand il y a 1 ou 2 vélos et qu'on en prédit 6 à 10, un petit écart fait grimper le pourcentage à 250 %. De même, certains R² par cas sont négatifs les jours calmes où les valeurs bougent peu, alors que le R² global est bon (0,798 pour HGB à 0,814 pour MLP). Cela confirme qu'il ne faut pas utiliser le MAPE comme mesure principale, et garder mae_macro, rmse, r2 et bias.

- Décision ou adaptation : Garder le MAPE uniquement comme info complémentaire dans errors.csv, et choisir les modèles avec mae_macro, rmse, r2 et bias.

- Partenaire, retour reçu et usage vérifié : Envoi officiel des quatre fichiers (scores.csv, errors.csv, coverage.csv, scores_by_counter.csv) à E2 (pour analyser les erreurs et biais par compteur) et à E5 (pour l'application).
 

### Date et journée : 27/11/2026
- Question ou objectif personnel : Est-ce que les différences entre les méthodes d'E2 (6 méthodes) et d'E3 (3 modèles, 3 horizons) sont de vrais écarts ou juste du bruit ? 

- Travail réalisé et outils utilisés : reliability.py

- Résultat et analyse critique :
E2 : HGB et MLP avec contexte battent clairement les deux références. Entre HGB et MLP, l'écart n'est que de 0,02 (entre -1,28 et +1,44), soit moins que l'écart entre graines du MLP (0,36) : on ne peut pas les départager. En validation, HGB semble meilleur le week-end (3,6 à 4,9 sur 17 jours) et MLP en semaine (environ 1,5), mais c'est à vérifier sur le test. 
E3 : Chronos-2 adapté v2 moins version gelée = -0,20 / -0,77 / -0,40 (24 / 72 / 168 h) : l'avantage n'est net qu'à 168 h ; la v1 est moins bonne que la version gelée ; à 168 h, adapté v2 et MLP se valent ; l'adaptation de TimesFM n'apporte rien. Les réglages de la v2 ont été choisis sur des cas déjà évalués en validation, le gain est donc un peu optimiste. La validation tombe sur l'été (2 jours fériés, 7 jours de pluie, ni grève ni grand froid).

- Prochaine étape : Évaluer les prévisions de test



### Date et journée : 28/11/2026
- Question ou objectif personnel : Que donnent les résultats de test sur les compteurs connus ? Quel modèle conseiller à E5 selon le cas ?

- Travail réalisé et outils utilisés : Rédaction du rapport, ajout de visuels, analyse des scores.

- Résultat et analyse critique :
Compteurs connus (E2) : HGB et MLP font nettement mieux que les calculs simples de référence. Sur la période de validation, les deux modèles sont presque à égalité (l'écart de 0,02 est plus petit que l'écart dû au hasard entre les essais du MLP). Sur la période de test (93 compteurs), le MLP devient meilleur en moyenne (17,4 contre 19,9 pour HGB), mais il est moins fiable : il manque environ 5 % des cas et fait beaucoup plus d'erreurs quand il pleut (26,7 contre 20,8). De plus, l'avantage de HGB le week-end ne se confirme pas au test.
Nouveaux compteurs (E3, validation uniquement, 5 compteurs) : Plus on a d'heures de mesures locales (de 24 h à 168 h), plus l'erreur baisse. Chronos-2 adapté v2 est le seul modèle utile sur les trois durées, et son gain reste vrai quand on le vérifie compteur par compteur. À l'inverse, adapter TimesFM prend beaucoup de temps de calcul sans améliorer les résultats.
Limites : La validation porte uniquement sur l'été, le test d'E2 dure seulement 45 jours en automne, et E3 n'a pas fourni de prévisions pour le test.

