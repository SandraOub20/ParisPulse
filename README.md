# ParisPulse 
## Observatoire prédictif des déplacements à vélo

Comprendre, analyser et prévoir la fréquentation cyclable à l'échelle d'un réseau.

ParisPulse est un projet collaboratif permettant d'explorer les compteurs vélo parisiens, de prévoir les 24 prochaines heures de fréquentation et de comparer les prévisions aux observations réelles.

Le projet couvre deux situations :

- **Sites connus** : prévision à partir de l'historique disponible et des données contextuelles.
- **Nouveaux sites** : prévision avec un budget limité d'historique local de 24, 72 ou 168 heures.

Les données, les modèles de prévision, les résultats d'évaluation et les visualisations sont réunis dans une application interactive développée avec Streamlit.

Le projet repose sur le sujet fourni (ParisPulse_Sujet_etudiants.pdf).

## 1. Installation et lancement de l'application

### Prérequis

- Git et Git LFS.
- uv, version 0.13.1 ou supérieure dans la série 0.13.x.
- Python 3.11, installé automatiquement par uv si nécessaire.
- unzip pour le lanceur Linux/macOS.
- Une connexion Internet pour la première installation, la récupération des ressources et le téléchargement initial des poids Chronos-2.
- Un espace disque suffisant pour les données décompressées, les dépendances et les modèles.

L'application peut fonctionner sur CPU. Une carte graphique dédiée n'est pas obligatoire.

### Installation sous Linux et macOS

Si uv n'est pas encore installé :

```bash
curl -LsSf https://astral.sh/uv/0.13.1/install.sh | sh
```

Rouvrir le terminal si nécessaire, puis récupérer le projet :

```bash
git lfs install
git clone -b dev https://github.com/SandraOub20/ParisPulse.git
cd ParisPulse
```

Depuis la racine du dépôt, exécuter :

```bash
./run.sh demo
```

Cette commande :

1. Vérifie la disponibilité de l'instantané E1 `hist-20261117`.
2. Récupère l'archive de données via Git LFS si nécessaire.
3. Décompresse les données dans les emplacements attendus.
4. Installe les dépendances verrouillées, dont celles du groupe deep learning (`dl`).
5. Lance l'application Streamlit.

L'application est accessible à l'adresse :

**http://localhost:8501**

Pour arrêter l'application, utiliser `Ctrl+C` dans le terminal.

### Lancements suivants

Une fois les données et les dépendances installées :

```bash
./run.sh app
```

Après une mise à jour du dépôt, il est recommandé de relancer :

```bash
./run.sh demo
```

### Installation sous Windows

L'utilisation de WSL2 permet de suivre les instructions Linux précédentes.

Pour une installation native sous Windows, depuis PowerShell, après avoir installé Git, Git LFS et uv :

```powershell
git lfs install
git clone -b dev https://github.com/SandraOub20/ParisPulse.git
cd ParisPulse

git lfs pull --include="livraison/hist-20261117.zip" --exclude=""
Expand-Archive -Path "livraison/hist-20261117.zip" -DestinationPath "." -Force

uv sync --locked --group dl
uv run --locked --group dl python -m streamlit run src/app/streamlit_app.py --server.address=127.0.0.1
```

Ouvrir ensuite http://localhost:8501.

### Gestion des dépendances

L'environnement est défini par les fichiers suivants :

| Fichier | Rôle |
| --- | --- |
| `pyproject.toml` | Déclaration des dépendances et configuration du projet |
| `uv.lock` | Verrouillage des versions des dépendances |
| `.python-version` | Version Python attendue |
| `requirements.txt` | Export des dépendances Python de base |
| `run.sh` | Installation, lancement et vérifications |
| `Dockerfile` | Environnement de développement conteneurisé |
| `compose.yaml` | Configuration Docker Compose |

Le fichier `requirements.txt` ne contient pas les dépendances spécifiques au deep learning. Pour utiliser l'application complète, privilégier `./run.sh demo` ou `uv sync --locked --group dl`.


## 2. Données et périmètre du projet

Le projet utilise l'instantané `hist-20261117`, préparé par l'équipe E1.

Il contient des comptages horaires couvrant la période du 16 octobre 2023 au 14 novembre 2026, ainsi que les informations nécessaires à l'identification des compteurs et à leur contextualisation.

| Indicateur | Valeur |
| --- | ---: |
| Compteurs directionnels dans l'inventaire | 113 |
| Compteurs de sites connus | 97 |
| Compteurs de nouveaux sites | 15 |
| Compteurs exclus | 1 |
| Horizon de prévision | 24 heures |
| Budgets d'historique local | 24, 72 et 168 heures |

Les données comprennent notamment :

- Les comptages horaires de vélos.
- L'identification et la localisation des compteurs.
- Les informations de qualité et les statuts des compteurs.
- Les données manquantes et les valeurs estimées.
- Les jours fériés et les vacances scolaires.
- Les grèves de transport.
- Les données météorologiques.

Les mesures réellement observées, les valeurs estimées et les heures sans mesure sont distinguées. Les valeurs imputées ne sont pas assimilées à des observations réelles pour l'évaluation.

Le projet applique également un délai simulé de publication de 24 heures afin de limiter les informations accessibles à l'origine de la prévision.

## 3. Fonctionnalités de l'application

L'application ParisPulse V2 comporte deux espaces principaux :

- **Prévision par compteur**.
- **Évaluation officielle E4**.

### 3.1. Exploration du réseau

L'interface permet :

- D'explorer les compteurs parisiens sur une carte interactive.
- De distinguer les sites connus, les nouveaux sites et les compteurs sans méthode de prévision disponible.
- De sélectionner un compteur et son sens de circulation.
- De consulter son statut et son historique.
- De choisir une date admissible pour réaliser une prévision.

Le calendrier est adapté aux données disponibles pour chaque compteur.

### 3.2. Prévision sur les sites connus - E2

Les méthodes accessibles depuis l'application sont :

| Méthode | Description |
| ---     | --- |
| HGB | Histogram Gradient Boosting, modèle proposé par défaut |
| MLP A | Réseau de neurones entraîné par E2 |
| MLP B | Variante entraînée avec masquage, proposée à titre expérimental |
| Référence hebdomadaire | Comptage de la même heure de la semaine précédente |
| Référence profil | Médiane des comptages correspondants des quatre semaines précédentes |
| Comparaison des références | Comparaison des deux méthodes de référence sur un même cas |

Les modèles HGB et MLP utilisent les ressources entraînées et livrées par E2. L'application n'effectue pas de réentraînement de ces modèles.

Lorsqu'un modèle refuse un cas, notamment en raison de sa date ou d'un historique insuffisant, un mécanisme de repli peut utiliser une méthode de référence.

La méthode effectivement utilisée et la raison du repli sont indiquées à l'utilisateur lorsqu'elles sont disponibles.

### 3.3. Prévision sur les nouveaux sites - E3

Pour les nouveaux sites, l'application propose :

- Une méthode de référence locale.
- Chronos-2 gelé, sans adaptation.
- Chronos-2 adapté v2 au profil local.
- La comparaison de Chronos-2 avant et après adaptation.
- La comparaison avec la référence locale.
- La consultation des prévisions archivées disponibles, notamment Chronos-2, TimesFM et MLP.


Le catalogue `src/app/cases-app.csv` définit les cas utilisés par l'application. Il est généré par `src/app/generate_app_cases.py`, sans modifier les cas officiels E4.

Le budget reste associé au compteur lorsque l'utilisateur change de date ou de méthode.

Les prévisions archivées permettent de consulter des résultats précédemment calculés, sans relancer l'inférence correspondante.

### 3.4. Visualisations et diagnostic

Pour chaque étude, l'application présente :

- Les prévisions horaires sur les 24 prochaines heures.
- Les observations réelles lorsqu'elles sont disponibles.
- Le nombre d'heures prédites.
- Le nombre d'heures obtenues par repli.
- La MAE indicative du cas.
- Le temps de calcul disponible.
- Les erreurs horaires de prévision.
- L'historique autorisé.
- Les données manquantes et les valeurs estimées.
- Les informations contextuelles disponibles.

Les graphiques distinguent les prévisions principales, les replis et les heures indisponibles.

Une heure sans prévision n'est jamais assimilée à une prévision de zéro vélo. Une heure sans observation évaluable n'est pas utilisée pour calculer l'erreur locale.

### 3.5. Évaluation officielle - E4

L'espace Évaluation officielle E4 permet de consulter séparément les résultats des sites connus et des nouveaux sites.

Les informations disponibles comprennent :

- La MAE macro.
- La RMSE.
- Le coefficient de détermination R².
- Le biais.
- Les nombres de cas et d'heures comparés.
- Les compteurs évaluables.
- La couverture des prévisions sur 24 heures.
- Les cas avec repli.
- La provenance des résultats.

Deux populations de comparaison sont proposées :

- `self` : chaque méthode est évaluée sur ses propres cas.
- `common_complete` : les méthodes sont comparées sur les mêmes cas complets.

Pour E3, les résultats officiels peuvent être filtrés selon les budgets de 24, 72 ou 168 heures. Ce filtre ne modifie pas le budget fixe d'un compteur dans le parcours individuel.

Les métriques officielles sont fournies par E4 et ne sont pas recalculées arbitrairement par l'interface.

### 3.6. Exports

L'utilisateur peut télécharger le cas sélectionné au format CSV et exporter l'étude au format ZIP.

| Fichier | Contenu |
| --- | --- |
| `cases.csv` | Paramètres et identifiant du cas |
| `forecasts.csv` | Prévisions horaires, méthodes et statuts |
| `manifest.json` | Métadonnées, provenance et résultat de l'évaluation locale disponible |
| `case_runs.csv` | Informations d'exécution et coûts, si disponibles |
| `observations.csv` | Observations réelles après révélation |
| `errors.csv` | Erreurs horaires après révélation |

Le guide détaillé de l'application est disponible dans [src/app/README.md](src/app/README.md).

## 4. Parcours de démonstration

Les exemples suivants permettent de découvrir rapidement les principaux comportements de l'application.

Sélectionner l'instantané `hist-20261117`, puis ouvrir l'onglet Prévision par compteur.

| Situation | Compteur | Date | Méthode |
| --- | --- | --- | --- |
| Prévision normale | 10 avenue de la Grande Armée -- SE-NO | 31/08/2026 | HGB |
| Prévision neuronale | 10 avenue de la Grande Armée -- SE-NO | 31/08/2026 | MLP A ou MLP B |
| Repli du modèle | 10 avenue de la Grande Armée -- SE-NO | 15/06/2026 | HGB |
| Historique difficile | 10 avenue de la Grande Armée -- SE-NO | 09/01/2025 | HGB |
| Nouveau site | Voie Georges Pompidou -- NE-SO | 01/07/2026 | Comparer Chronos-2 avant et après adaptation |

Identifiants des compteurs :

- Grande Armée : `100044494-353504987`.
- Voie Georges Pompidou : `100042374-110042374`.

Pour le nouveau site, le budget fixe associé au compteur est de 72 heures.

Après avoir sélectionné une méthode, cliquer sur **Calculer la prévision**, puis consulter les résultats, les statuts horaires, l'historique et les données manquantes.

Pour consulter les comparaisons globales des méthodes, ouvrir l'onglet **Évaluation officielle E4**.

Ces exemples servent à vérifier le fonctionnement de l'application. Ils ne constituent pas une mesure des performances globales des modèles.

## 5. Résultats scientifiques

### 5.1. Résultats de validation - Sites connus

Protocole `proto-v1`, instantané `hist-20261117`, origines de juillet et août 2026.

Les résultats sont exprimés en MAE macro, en vélos par heure, calculée comme une moyenne entre compteurs. Une valeur faible indique une erreur plus faible.

Résultats officiels E4 sur 95 compteurs évaluables :

| Méthode | MAE macro |
| --- | ---: |
| MLP A -- graine 0 | 22,23 |
| HGB | 22,25 |
| Médiane des quatre semaines précédentes | 27,01 |
| Même heure la semaine précédente | 29,75 |

L'écart entre le MLP et le HGB est inférieur à la dispersion observée entre trois graines du MLP (0,36).

La règle de sélection définie dans l'expérience EXP-E2-03 retient donc le HGB comme modèle de référence proposé par défaut dans l'application.

Sources :

- [Scores officiels E2](data/evaluation/proto-v1/EXP-E2/scores.csv).
- [Expérience EXP-E2-03](reports/experiments/EXP-E2-03.md).

### 5.2. Résultats de validation - Nouveaux sites

Résultats E4 sur cinq compteurs de validation, pour les différents budgets d'historique local.

| Budget | Chronos-2 gelé | Chronos-2 adapté v1 | Chronos-2 adapté v2 | TimesFM 2.5 gelé | TimesFM 2.5 adapté v2 | MLP E2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 h | 26,09 | 26,21 | 25,89 | 27,98 | 27,68 | Non applicable |
| 72 h | 22,83 | 23,23 | 22,06 | 22,55 | 22,61 | Non applicable |
| 168 h | 19,67 | 19,92 | 19,27 | 19,79 | 19,90 | 18,80 |

Chronos-2 adapté v2 est le modèle candidat retenu par E3. À 168 heures, le MLP d'E2 obtient une MAE inférieure, mais il n'est pas applicable aux budgets de 24 et 72 heures.

L'adaptation v2 de Chronos-2 ne consiste pas à réentraîner le modèle. Elle combine sa prévision avec le profil horaire calculé sur l'historique local :

```text
Prévision adaptée = max(0, poids × Chronos-2 + (1 − poids) × profil local)
```

Les poids sélectionnés par E3 sont respectivement de 0,80, 0,80 et 0,85 pour les budgets de 24, 72 et 168 heures.

Ces poids ont été choisis à partir des cas de validation qui servent également à évaluer l'adaptation. Les gains mesurés peuvent donc être optimistes et doivent être confirmés sur des données indépendantes.

Sources :

- [Scores officiels E3](data/evaluation/proto-v1/EXP-E3/scores.csv).
- [Expérience Chronos-2 adapté v2](reports/experiments/E3-chronos-adapted-v2.md).
- [Expériences TimesFM](reports/experiments/E3-google-adapted-v2.md).

### 5.3. Test final - Sites connus

L'équipe E2 a publié le 27 novembre 2026 une expérience sur la période de test final, du 1er octobre au 14 novembre 2026.

Cette expérience porte sur 4 365 cas attendus, dont 3 966 comparés, correspondant à 93 compteurs évaluables.

| Méthode | MAE macro sur le test |
| --- | ---: |
| MLP B -- expérimental | 16,86 |
| MLP A | 17,41 |
| HGB | 19,86 |
| Même heure la semaine précédente | 25,16 |
| Médiane des quatre semaines précédentes | 27,64 |

Ces résultats proviennent de l'évaluation réalisée par E2 et restent à confirmer par E4.

Ils sont distincts des résultats officiels de validation affichés dans l'application.

Le HGB reste le modèle sélectionné par défaut conformément à la décision prise avant la lecture du test final. Les résultats du test ne sont pas utilisés pour modifier rétroactivement les choix de modèles.

Source : [EXP-E2-TEST](reports/experiments/EXP-E2-TEST.md).

## 6. Architecture et organisation du projet

Le projet est organisé en cinq équipes complémentaires.

| Équipe | Responsabilité | Documentation |
| --- | --- | --- |
| E1 | Collecte, préparation, qualité des données et contexte | [src/data](src/data/README.md) |
| E2 | Modèles de prévision sur les sites connus | [src/models/known](src/models/known/README.md) |
| E3 | Modèles et adaptation sur les nouveaux sites | [src/models/new](src/models/new/README.md) |
| E4 | Protocole, évaluation, scores et couverture | [src/eval](src/eval/README.md) |
| E5 | Application, intégration, visualisations et exports | [src/app](src/app/README.md) |

### Flux d'intégration

```mermaid
flowchart LR
    E1[E1 - Données et contexte] --> E2[E2 - Sites connus]
    E1 --> E3[E3 - Nouveaux sites]
    E1 --> E4[E4 - Évaluation]
    E2 --> E4
    E3 --> E4
    E1 --> E5[E5 - Application Streamlit]
    E2 --> E5
    E3 --> E5
    E4 --> E5
    E5 --> U[Utilisateur]
```

L'application réutilise les interfaces des équipes de modélisation et les résultats fournis par E4, sans dupliquer l'entraînement des modèles ni le calcul des scores officiels.

### Principaux répertoires

| Répertoire | Contenu |
| --- | --- |
| `src/data/` | Collecte et préparation des données |
| `src/models/known/` | Modèles pour les sites connus |
| `src/models/new/` | Modèles pour les nouveaux sites |
| `src/eval/` | Protocole et évaluation |
| `src/app/` | Application Streamlit et services d'intégration |
| `src/app/dashboard/` | Graphiques et visualisations |
| `config/` | Configuration du projet |
| `livraison/` | Archive des données E1 |
| `data/processed/` | Données préparées après extraction |
| `data/prediction_results/` | Résultats des prévisions et expériences |
| `data/evaluation/` | Cas, scores, couverture et provenance |
| `artifacts/models/` | Modèles entraînés et paramètres d'adaptation |
| `tests/` | Tests automatisés |
| `notebooks/` | Notebooks expérimentaux |
| `reports/experiments/` | Fiches d'expérience |
| `reports/teams/` | Rapports collectifs |
| `reports/individual/` | Journaux individuels |
| `doc/` | Documentation technique et scientifique |

Certains anciens modules et scripts de démonstration sont conservés pour documenter les étapes de développement. Le point d'entrée de l'application finale est `src/app/streamlit_app.py`.

## 7. Validation technique

Une campagne de validation documentée par E5 a été réalisée sur le commit `2254614f34c86029363c2af95308c1b8a306ce84`.

| Vérification | Résultat consigné |
| --- | --- |
| Tests automatisés | 570 tests réussis |
| Sous-tests | 2 réussis |
| Ruff lint | Aucune erreur |
| Vérification du verrouillage uv | Cohérente |
| Ruff format | 91 fichiers correctement formatés |
| Fichiers restant à reformater | 11 |

Ces résultats correspondent à la version testée et ne constituent pas une nouvelle exécution des tests sur chaque commit ultérieur.

Les contrôles manuels et automatisés portent notamment sur :

- La navigation et la sélection des compteurs.
- Les prévisions sur les sites connus et nouveaux.
- La gestion des données manquantes.
- Les mécanismes de repli.
- La comparaison avant et après adaptation.
- La validation des formats CSV.
- Le chargement des scores officiels E4.
- Les exports.
- Le redémarrage de l'application.

Le détail de la validation est disponible dans le [guide E5](src/app/README.md).

### Exécuter les vérifications

Depuis la racine du dépôt, après installation des dépendances :

```bash
./run.sh setup --group dl
./run.sh test
./run.sh check
```

Pour exécuter uniquement les principaux tests d'intégration E5 :

```bash
./run.sh test \
  tests/test_v1_service.py \
  tests/test_v2_service.py \
  tests/test_dashboard_coverage.py \
  tests/test_e5_dashboard_comparison.py \
  tests/test_e5_evaluation_service.py \
  tests/test_e5_streamlit_navigation.py \
  tests/test_prediction_validation.py \
  tests/test_prediction_csv_validation.py
```

Les contrôles de formatage sont distincts de la validation fonctionnelle et scientifique.

## 8. Reproductibilité des expériences

Après installation de l'environnement et préparation des données, les scripts des équipes peuvent être exécutés indépendamment de l'application.

### Recalculer des prévisions HGB

Depuis la racine du dépôt :

```bash
export PYTHONPATH=.

uv run --locked --group dl python -m src.models.known.predict \
  --cases data/evaluation/proto-v1/cases.csv \
  --snapshot hist-20261117 \
  --experiment MON-ESSAI \
  --variant hgb \
  --batch
```

Les variantes disponibles comprennent `reference`, `reference_profile`, `mlp` et `hgb`. L'option `--batch` concerne les modèles MLP et HGB.

Les expériences doivent respecter le découpage temporel et les restrictions relatives au test final.

### Recalculer les scores à partir des prévisions livrées

Cette opération est facultative pour l'utilisation de l'application, car les scores officiels sont déjà présents dans le dépôt.

```bash
(cd data/prediction_results && unzip -o EXP-E2/EXP-E2-predictions.zip)

uv run --locked --group dl python -m src.eval.backtest
```

Attention : cette procédure peut réécrire les fichiers de résultats présents dans `data/evaluation/proto-v1/EXP-E2/` et `EXP-E3/`.

Les fichiers volumineux générés pendant le recalcul ne doivent pas être ajoutés au dépôt sans vérification. Il est recommandé de réaliser ces expériences dans une copie de travail distincte.

Les protocoles, paramètres et résultats détaillés sont disponibles dans [reports/experiments/](reports/experiments/).

## 9. Limites et points de vigilance


- Le HGB ne peut pas produire directement une prévision pour une date antérieure à sa coupure d'apprentissage du 1er juillet 2026. Un repli est utilisé lorsqu'il est disponible.
- Les prévisions archivées sont limitées aux cas et méthodes effectivement présents dans les fichiers fournis.
- Une absence de mesures cibles peut empêcher le calcul de la MAE, même lorsqu'une prévision est disponible.
- Le calendrier des sites connus est borné par les dates des mesures disponibles pour chaque compteur.
- Les dates relevant du test final doivent être utilisées conformément aux règles du protocole et au gel des choix.
- Des écarts de formatage Ruff subsistent dans la version de validation documentée.
- Le fond de carte et le téléchargement initial de certains modèles nécessitent une connexion Internet.

La MAE locale affichée lors de l'étude d'un compteur ne doit pas être confondue avec la MAE macro officielle d'E4.

## 10. Documentation et livrables

| Document | Contenu |
| --- | --- |
| [Guide de l'application E5](src/app/README.md) | Installation, utilisation et fonctionnalités |
| [Visualisations E5](src/app/dashboard/README.md) | Composants graphiques |
| [Rapport collectif E5](reports/teams/E5_RAPPORT.md) | Architecture, intégration et expérimentation |
| [Rapport E2](reports/teams/E2_RAPPORT.md) | Modèles et expériences sur les sites connus |
| [Rapport E3](reports/teams/E3-RAPPORT.md) | Modèles et adaptation sur les nouveaux sites |
| [Livraison E1](livraison/README.md) | Données, qualité et préparation |
| [Architecture](doc/ARCHITECTURE.md) | Organisation technique et flux |
| [Environnement](doc/ENVIRONNEMENT.md) | Dépendances et outils |
| [Contrats](doc/CONTRATS.md) | Formats et interfaces entre équipes |
| [Protocole d'évaluation](doc/PROTOCOLE_EVALUATION.md) | Règles d'évaluation |
| [Fiches d'expérience](reports/experiments/) | Hypothèses, contrôles et résultats |
| [Rapports collectifs](reports/teams/) | Contributions des équipes |
| [Journaux individuels](reports/individual/) | Contributions et analyses individuelles |
| [Suivi et remise](doc/SUIVI_ET_REMISE.md) | Exigences et critères d'évaluation |
| [Gabarits](doc/templates/README.md) | Formats communs |
| [Bibliographie](doc/BIBLIOGRAPHIE.md) | Sources et références scientifiques |
| [Plan du projet](PLAN_PROJET.md) | Organisation, objectifs et risques |

---

ParisPulse - Projet collaboratif de prévision de la fréquentation cyclable, réunissant les contributions des équipes E1, E2, E3, E4 et E5.