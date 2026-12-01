# Journal Individuel - Isabel Fabrega (E4 - Évaluation)

## 10 / 11 / 2026 - Discussion et choix des métriques

- **Question / objectif personnel**

    Quelles métriques utiliser lors de l'évaluation et de la comparaison de modèles de prédiction ? Comprendre le projet et l'objectif recherché.

- **Travail réalisé et outils utilisés**

    Recherche individuelle de différentes métriques et discussion en équipe pour faire le choix, ainsi que pour répartir le travail.

- **Comparaison ou contrôle effectué**

    Regard objectif sur les différentes métriques possibles et sur la manière dont elles pourraient être appliquées dans un contexte de prédiction de séries temporelles.
    Discussion avec d'autres équipes, notamment l'équipe 5, pour approfondir la compréhension du sujet et pouvoir faire une sélection plus précise.

- **Décision**

    Nous avons décidé de continuer avec les métriques suivantes :
    - **MAE** : la métrique la plus facile à interpréter ; le sujet recommande son utilisation.
    - **RMSE** : permettrait de mettre en évidence des erreurs plus importantes que celles que la MAE ne montrerait pas nécessairement.
    - **R2** : donne une idée générale de la capacité du modèle à prendre en compte les variations possibles, notamment lors d'une période de températures importantes.

- **Prochaine étape**

    Mettre les métriques en code, enregistrer les résultats dans un fichier CSV, tester les métriques sur des valeurs réelles.

## 20 / 11 / 2026 - Première version de la collecte des résultats

- **Question / objectif personnel**

    Comment utiliser les métriques disponibles pour créer un document qui facilitera la comparaison des modèles ?

- **Travail réalisé et outils utilisés**

    Reprise des fonctions du fichier `metrics.py` dans le but de rassembler les résultats dans deux fichiers CSV :
    - **`error.csv`** : métriques par heure. Les colonnes du fichier sont les suivantes :
        - `case_id` / `counter_id` / `target_timestamp` / `is_scoreable` / `y_true` / `snapshot_id` : informations sur le cas, tirées du fichier `cases.csv` créé par l'équipe 4.
        - `horizon` / `method_run_id` / `y_pred` / `protocol_id` : informations sur les prédictions réalisées (comment elles sont réalisées, résultats), tirées des fichiers `*.pred.csv` des équipes 2 et 3.
        - `MAE` / `R2` / `RMSE` : métriques que nous cherchons à analyser, une ligne par cas.
    - **`scores.csv`** : métriques par méthode. Les colonnes du fichier sont les suivantes :
        - `scenario` / `temporal_split` / `comparison_population_id` / `n_expected_cases` / `n_evaluable_counters` / `snapshot_id` : informations sur les données d'origine, tirées ou créées à partir du fichier `cases.csv`.
        - `experiment_id` / `method_run_id` / `protocol_id` : informations sur la réalisation des prédictions, tirées des fichiers `*.pred.csv`.
        - `n_complete_cases` / `n_compared_cases` / `n_compared_hours` / `mae_macro` / `rmse` / `r2` / `bias` / `coverage_24h` / `n_fallback_cases` : les métriques que nous observons pour comparer les différents modèles.

    Utilisation des bibliothèques Python numpy et pandas, en plus du fichier `metrics.py`.

    Une fonction principale par fichier CSV, avec quelques fonctions auxiliaires pour faciliter la lecture du code. \
    Le fichier `metrics.py` contenait plusieurs erreurs que j'ai corrigées au fur et à mesure de ce travail ; cependant, une nouvelle version du fichier avait été publiée entre-temps.

- **Comparaison ou contrôle effectué**

    Fichiers CSV créés, résultats comparés avec ceux trouvés à la main.

- **Données, protocole et versions**

    Protocole 0 utilisé avec les données de prédiction de l'équipe 2, plus précisément celles obtenues avec la première version du modèle `reference_profile-measured`. \
    Première version du fichier `metrics.py` utilisée.

- **Analyse critique et décision**

    Cette première version du code a été partagée avec l'équipe afin d'avoir un deuxième avis sur le travail réalisé. \
    À cause d'un malentendu, certaines colonnes avaient été mal implémentées, notamment `n_complete_cases` et `n_compared_cases`. Décision d'ajouter une colonne `absolute_error` dans `error.csv`, en plus des métriques déjà présentes.

- **Prochaine étape**

    - Modifier les fonctions pour qu'elles utilisent celles du nouveau fichier `metrics.py`.
    - Implémenter les changements et les corrections nécessaires.
    - Nettoyer le fichier et le faire fonctionner correctement avec le reste du projet.
    - Une fois que les prédictions des équipes 2 et 3 seront réalisées avec le protocole 1, produire les fichiers CSV d'évaluation pour leurs modèles.

## 23 / 11 / 2026 - Création de `eval_output.py`

- **Question / objectif personnel**

    Finaliser le script pour automatiser la création des fichiers d'évaluation et corriger les fonctions de création de CSV.

- **Travail réalisé et outils utilisés**

    Dans `eval_output`, implémentation de trois fonctions : deux pour la collecte d'informations et la création des fichiers `error.csv` et `scores.csv`, et la dernière pour la création d'un nouveau fichier CSV :

    - **`coverage.csv`** : métriques par cas. Les colonnes du fichier sont les suivantes :
        - `case_id` / `counter_id` / `origin` / `local_budget_hours` / `protocol_id` / `snapshot_id` : informations sur les données d'origine, tirées du fichier `cases.csv`.
        - `scenario` / `method_run_id` : informations sur les prédictions, tirées des fichiers `*.pred.csv`.
        - `coverage_status` / `n_predicted_hours` / `is_complete_24h` / `status_reason` : métriques permettant de savoir si le cas a été correctement prédit sur 24 h ; dans le cas contraire, `status_reason` indique pourquoi.

    En plus de l'ajout de cette fonction, le fichier `error.csv` a été modifié par l'ajout d'une métrique (`absolute_error`). \
    Les fonctions de la nouvelle version de `metrics.py` ont été correctement ajoutées aux fonctions.

- **Comparaison ou contrôle effectué**

    Création des fichiers CSV, vérification de ces fichiers à l'aide du fichier de test `check_evals.py`.

- **Données, protocole et versions**

    Protocole 1 utilisé avec les données de prédiction des équipes 3 et 2.

- **Analyse critique et décision**

    À partir des résultats des tests réalisés, plusieurs erreurs ont été mises en évidence. \
    Le fichier a été correctement corrigé, mais à cause d'un problème avec mon ordinateur, un autre membre de l'équipe a dû intégrer les fichiers d'évaluation et le contenu de `eval_output.py` dans `backtest.py`.

- **Prochaine étape**

    Relecture finale des fichiers. 


## Conclusion

Lors de ce projet, j'ai été chargée de la collecte et de l'envoi des métriques. Cela m'a permis d'utiliser mes compétences dans un cas réel, tout en me rappelant des notions indispensables : la comparaison de modèles n'est fiable que si les règles sont identiques pour tous (mêmes cas, mêmes heures évaluées, même protocole), et un deuxième regard sur le code est essentiel pour repérer les erreurs d'interprétation.


