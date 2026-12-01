# Journal individuel - Alizée (E4 évaluation)

## 10/11/2026 - Première version de `metric.py`

- **Question ou objectif personnel :**
    Mettre en place les premières fonctions d'évaluation permettant de mesurer les performances des prévisions, à la fois pour chaque compteur et de manière globale pour chaque modèle.

- **Travail réalisé et outils utilisés :**
    - création d'une première version de `src/eval/metrics.py`, avec Python, Numpy, pandas et Scikit-learn. Le fichier contient trois fonctions principales :
    
    - `calculate_metrics()` : calcule la MAE, la MAPE, la RMSE et le R² à partir des valeurs réelles et prédites
    - `calculate_by_counter()`  : calcule ces métriques séparément pour chaque couple modèle-compteur
    - `calculate_global_metrics()` : calcule les moyennes de métriques entre les compteurs, séparément pour chaque modèle

    - ajout de plusieurs contrôles : vérification de la taille des tableaux, exclusion des valeurs non finies et exclusion des observations réelles égales à zéro pour le calcul de la MAPE

- **Expérience ou contrôle effectué :**
    Vérifications pour gérer les cas où les données absentes ou insuffisantes. Par exemple, si aucune paire de valeurs valides n'est disponible, les métriques sont retournées à `NaN`. Le R² est également laissé à `NaN` lorsque le nombre d'observations est insuffisant ou quqe les valeurs réelles sont constantes.

- **Versions et liens vers les fichiers/résultats :**
    Première version de `metrics.py`
    Résultats : fonctions de calcul développées, tester sur donnés fictives

- **Résultat et analyse critique :**
    Les tests sur données fictives ont permis de vérifier le fonctionnement général des fonctions de calcul.
    Cette première version permettrait de calculer les métriques (MAE, MAPE, RMSE et R²) individuellement par compteur, puis d'obtenir une moyenne globale par modèle, en donnant le même poids à chaque compteur.
    Cependant, elle ne prend pas en compte les formats de fichier CSV ni les identifiants spécifiques du projet ParisPulse.

- **Décision ou adaptation :**
    Cette première implémentation a servi de base. Il a ensuite falllu adapter les fonctions aux fichiers CSV du projet, à leur structure réelle et pour l'intégration au `backtest.py`.

- **Partenaire, retour reçu et usage vérifié :**
    Cette première version a été développée individuellement et testée uniquement sur des données fictives. Elle n'a pas encore été vérifiée avec les données produites par les équipes E2 et E3. Lors de la présentation d'avancement, le professeur a proposé de revoir la méthode d'évaluation, notamment en s'appuyant sur une vérification par cas

- **Prochaine étape :**
    Révision de l'approche initiale et adaptation aux formats de données du projet, puis assurer son intégration avec le script de `backtest.py`


---

## 17/11/2026 au 24/11/2026 - Adaptation des métriques et vérification du `backtest.py`

- **Question ou objectif personnel**
    Adapter le calcul des métriques aux besoins du projet ParisPulse et garantir la cohérence des données utilisées pour l'évaluation des prévisions

- **Travail réalisé et outils utilisés:**
    - Adaptation de `metrics.py` à la structure des fichiers et aux exigences du projet (template repris)
    - Ajout de vérifications concernant l'alignement temporel des prévisions, les données manquantes, les doublons et la validité des observations et des prévisions
    - Mise en place du calcul des métriques par cas, afin de conserver une évaluation détaillée de chaque cas
    - Après l'implémentation de `backtest.py` par les autres membres de l'équipe, participation à la vérification de sa cohérence avec les attentes du projet
    - Création d'un script de vérification pour examiner le fonctionnement du backtest et identifier les éventuels écarts
    -Utilisation de Python, Pandas, Numpy et Git

- **Expérience ou contrôle effectué :**
    Vérification des contrôles intégrés dans `metrics.py`. Utilisation d'un script pour confronter le fonctionnnement de `backtest.py` aux spécifications attendues

- **Versions et liens vers les fichiers/résultats :**
    - `src/eval/Metrics.py` (première version revue sur Team4), `src/eval/metrics.py` (version final sur Team4-sher)
    - `src/eval/backtest.py`
    - Script de vérification: `src/eval/check/check_evals.py` (script revue par les autres membres)
    - Dépôt GitHub: brancche `Team4-sher` et `Team4`

- **Résultat et analyse critique :**
    L'adaptation de `metrics.py` a premis de renforcer les contrôles en amont du calcul des métriques et de mieux prendre en compte les cas partiels ou les données non évaluables. Le calcul par cas permet également de conserver une analyse détaillée des performances. La vérification du backtest a ensuite permis d'examiner sa cohérence avec les données réelles réelles restait toutfois à effectuer

- **Partenaire, retour reçu et usage vérifié :**
    Le nouveau fichier `metrics.py`, intégrant les vérifications de cohérence des données et le calcul des métriques par cas, a été utilisé par les membres de l'équipe chargé de la visualisation et du backtest des données

- **Prochaine étape :**
    Cette version a été intégrée au travail de l'équipe et réutilisée pour la partie visualisation et backtest, ce qui confirme son utilité dans le processus d'analyse des résultats.


---
