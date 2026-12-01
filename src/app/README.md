# ParisPulse V2 - Équipe 5 : Application et intégration

## 1. Présentation et objectifs

L'équipe 5 est responsable du développement de l'application ParisPulse et de l'intégration des contributions des autres équipes au sein d'une interface commune.

L'application est développée **en Python avec Streamlit**. Elle permet d'explorer les compteurs vélo parisiens, de prévoir les 24 prochaines heures de fréquentation, de comparer les prévisions aux observations réelles et de consulter les résultats officiels d'évaluation.

Les principaux objectifs de l'équipe sont :

- Intégrer les données et le contexte fournis par E1.
- Intégrer les modèles de prévision E2 pour les sites connus.
- Intégrer les modèles E3 pour les nouveaux sites disposant d'un historique limité.
- Exploiter les cas et les résultats d'évaluation fournis par E4.
- Proposer une interface interactive, cohérente et accessible.
- Rendre visibles les données manquantes, les replis des modèles et les échecs de prévision.
- Garantir la traçabilité des résultats à travers les exports.
- Vérifier le fonctionnement de l'application par des tests automatisés et des contrôles manuels.


## 2. Installation et lancement

### 2.1. Prérequis

- Git et Git LFS.
- Python 3.11.
- uv, version 0.13.1 ou supérieure dans la série 0.13.x.
- unzip sous Linux et macOS.
- Une connexion Internet pour l'installation initiale et le téléchargement des ressources nécessaires.
- Un espace disque suffisant pour les données, les dépendances et les modèles.


### 2.2. Première installation sous Linux ou macOS

Si uv n'est pas installé :

```bash
curl -LsSf https://astral.sh/uv/0.13.1/install.sh | sh
```

Rouvrir le terminal si nécessaire, puis récupérer le dépôt :

```bash
git lfs install
git clone -b dev https://github.com/SandraOub20/ParisPulse.git
cd ParisPulse
```

Depuis la racine du dépôt :

```bash
./run.sh demo
```

Cette commande prépare automatiquement l'instantané de données `hist-20261117`, installe les dépendances verrouillées, notamment celles du groupe deep learning, puis lance l'application Streamlit.

L'application est accessible à l'adresse :

**http://localhost:8501**

### 2.3. Lancements suivants

Lorsque les ressources et les dépendances sont déjà installées :

```bash
./run.sh app
```

Après une mise à jour importante du dépôt, utiliser de nouveau :

```bash
./run.sh demo
```

Pour arrêter le serveur, utiliser `Ctrl+C`.

### 2.4. Installation sous Windows

L'utilisation de WSL2 permet de suivre la procédure Linux.

Pour une installation native sous Windows, depuis PowerShell et après installation des prérequis :

```powershell
git lfs install
git clone -b dev https://github.com/SandraOub20/ParisPulse.git
cd ParisPulse

git lfs pull --include="livraison/hist-20261117.zip" --exclude=""
Expand-Archive -Path "livraison/hist-20261117.zip" -DestinationPath "." -Force

uv sync --locked --group dl
uv run --locked --group dl python -m streamlit run src/app/streamlit_app.py --server.address=127.0.0.1
```

Le premier calcul Chronos-2 peut nécessiter le téléchargement des poids publics `amazon/chronos-2` depuis Hugging Face.

Le fond de carte OpenStreetMap nécessite également une connexion Internet. Les données, les modèles entraînés E2 et les prévisions archivées sont exploités à partir des ressources locales du projet.

### 2.5. Technologies utilisées

| Technologie | Utilisation |
| --- | --- |
| Python 3.11 | Développement de l'application |
| Streamlit | Interface utilisateur |
| Folium et streamlit-folium | Carte interactive |
| Plotly | Graphiques interactifs |
| pandas et NumPy | Manipulation et préparation des données |
| scikit-learn | Exécution des modèles classiques E2 |
| PyTorch | Exécution des modèles neuronaux |
| Chronos-2 | Prévision sur les nouveaux sites |
| pytest | Tests automatisés |
| Ruff | Vérification et formatage du code |
| uv | Gestion reproductible des dépendances |
| Git et GitHub | Collaboration, intégration et versionnement |


## 3. Données et périmètre de l'application

L'application exploite l'instantané E1 `hist-20261117`.

Les données couvrent la période du 16 octobre 2023 au 14 novembre 2026.

| Périmètre | Nombre de compteurs directionnels |
| --- | ---: |
| Tout le réseau | 113 |
| Sites connus E2 | 97 |
| Nouveaux sites E3 | 15 |
| Compteurs exclus | 1 |

Les fichiers principaux sont situés dans `data/processed/hist-20261117/`.

| Fichier | Utilisation |
| --- | --- |
| `counters.csv` | Identifiants, localisation et sens des compteurs |
| `counts.csv` | Comptages horaires |
| `inventory_quality.csv` | Qualité, statut et rôle spatial des compteurs |
| `context.csv` | Calendrier, grèves et météo |
| `selection_summary.json` | Répartition des sites selon leurs rôles |

L'application distingue les véritables observations, les données estimées par E1 et les heures sans valeur disponible.

Les données imputées ne sont pas assimilées à des observations réelles pour le calcul des erreurs.


## 4. Organisation de l'interface

L'application comporte deux onglets principaux :

| Onglet | Objectif |
| --- | --- |
| Prévision par compteur | Explorer un compteur et réaliser une étude individuelle |
| Évaluation officielle E4 | Consulter les résultats agrégés des modèles |

La barre latérale permet de sélectionner l'instantané de données et le périmètre d'étude.

Trois périmètres sont disponibles :

- **Tout le réseau** : ensemble des compteurs de l'inventaire.
- **Sites connus** : compteurs relevant du rôle `S_train`.
- **Nouveaux sites** : compteurs relevant des rôles `S_dev_new` et `S_test_new`.

La navigation entre les deux espaces permet de distinguer l'étude d'un cas individuel de l'analyse globale des performances.

## 5. Carte interactive et sélection des compteurs

La carte permet de visualiser la localisation des compteurs vélo parisiens.

Les marqueurs distinguent :

| Couleur | Signification |
| --- | --- |
| Vert/turquoise | Sites connus, relevant d'E2 |
| Bleu | Nouveaux sites, relevant d'E3 |
| Gris | Compteurs présents dans l'inventaire sans méthode de prévision disponible |

La sélection peut être effectuée directement sur la carte ou depuis le menu **Choix du compteur**.

Le menu permet de distinguer plusieurs compteurs situés au même emplacement, notamment lorsqu'ils correspondent à des sens de circulation différents.

Le statut du compteur issu de l'inventaire E1 est également affiché : retenu, robustesse, réservé à la validation, réservé au test ou exclu.

### Gestion des dates

Pour les sites connus, le calendrier est adapté à chaque compteur.

La première date admissible dépend des premières mesures disponibles et du délai de publication.

La dernière date sélectionnable correspond à la dernière journée comportant une mesure réelle.

Les dates situées en dehors de cette plage sont volontairement désactivées.

## 6. Prévision sur les sites connus - E2

Pour réaliser une prévision sur un site connu :

1. Sélectionner le périmètre Sites connus.
2. Choisir le compteur et son sens.
3. Sélectionner une date de départ.
4. Choisir une méthode.
5. Cliquer sur Calculer la prévision.

La prévision commence à minuit, heure de Paris, et couvre 24 horizons horaires.

### 6.1. Méthodes disponibles

| Méthode | Description |
| --- | --- |
| HGB (modèle entraîné) | Histogram Gradient Boosting avec contexte, proposé par défaut |
| MLP A (modèle entraîné) | Réseau de neurones entraîné par E2 |
| MLP B (masqué, expérimental) | Variante neuronale entraînée avec masquage |
| Même heure la semaine précédente | Référence hebdomadaire |
| Médiane des quatre semaines précédentes | Référence fondée sur un profil hebdomadaire |
| Comparer les deux références | Comparaison des deux références sur le même cas |


### 6.2. Modèles entraînés intégrés

| Modèle | Identifiant |
| --- | --- |
| HGB | `e2-hgb-ctx-20260701-s0-b357` |
| MLP A | `e2-mlp-ctx-20260701-s0-9ce9` |
| MLP B | `e2-mlp-ctx-20260701-s0-37f5` |

Les modèles et leurs métadonnées sont disponibles dans [artifacts/models/](../../artifacts/models/).

Le HGB reste la méthode proposée par défaut conformément à la décision prise par E2 lors de la validation.

MLP A et MLP B sont accessibles directement depuis l'interface. MLP B conserve son statut expérimental.

Aucun réentraînement de ces modèles n'est effectué par l'application.

### 6.3. Gestion des refus et des replis

Un modèle peut refuser un cas pour plusieurs raisons, notamment :

- Date antérieure à sa coupure d'apprentissage.
- Site absent du domaine d'apprentissage.
- Historique insuffisant.
- Contexte nécessaire indisponible.
- Sortie du modèle inexploitable.

## 7. Prévision sur les nouveaux sites - E3

Le parcours E3 concerne les compteurs disposant d'un historique local limité.

Il permet d'étudier la capacité des modèles à prévoir la fréquentation d'un nouveau site sans disposer d'un historique complet comparable à celui des sites connus.

### 7.1. Budgets d'historique local fixes

L'application utilise trois budgets :

- 24 heures, soit un jour.
- 72 heures, soit trois jours.
- 168 heures, soit sept jours.

Chaque couple compteur/site reçoit un budget fixe attribué de manière déterministe.

Le budget est affiché dans l'interface. Il ne peut pas être modifié librement dans le parcours individuel.

Il reste identique lorsque l'utilisateur change de date ou de méthode pour le même compteur.

### 7.2. Catalogue des cas de l'application

Les cas E3 utilisés par l'application sont définis dans :

```text
src/app/cases-app.csv
```

Ce catalogue contient 760 cas issus des cas officiels E4 et filtrés selon les budgets attribués.

Le fichier est généré par :

```text
src/app/generate_app_cases.py
```

Pour régénérer le catalogue depuis la racine du dépôt :

```bash
uv run --locked --group dl python -m src.app.generate_app_cases
```

Cette opération :

1. Charge les cas officiels E4.
2. Sélectionne les cas `new_site`.
3. Identifie les couples compteur/site.
4. Attribue les budgets de manière déterministe.
5. Conserve les cas correspondant au budget attribué.
6. Vérifie qu'un seul budget est associé à chaque couple.
7. Génère `cases-app.csv`.

Les fichiers officiels d'E4 ne sont pas modifiés.

Cette commande n'est pas nécessaire pour utiliser l'application, puisque le catalogue généré est déjà fourni dans le dépôt.

### 7.3. Méthodes disponibles

| Méthode | Description |
| --- | --- |
| Référence locale E3 | Méthode de référence utilisant l'historique local autorisé |
| Chronos-2 gelé | Modèle préentraîné, sans adaptation locale |
| Chronos-2 adapté v2 | Prévision Chronos-2 combinée avec un profil horaire local |
| Comparer Chronos-2 avant et après adaptation | Comparaison sur le même historique local |
| Comparer la référence locale et Chronos-2 | Comparaison d'une référence avec Chronos-2 |
| Prévisions archivées | Consultation des résultats E3 déjà calculés |

### 7.4. Adaptation locale de Chronos-2

L'adaptation combine la prévision du modèle avec la médiane des observations locales correspondant à la même heure de Paris.
Si le profil local n'est pas disponible pour une heure, la prévision Chronos-2 est conservée.

Les poids sont stockés dans :

```text
artifacts/models/e3-chronos2-adapted-v2/blend_weights.json
```

La comparaison avant/après adaptation utilise le même historique local autorisé. Le service vérifie la cohérence du support utilisé par les méthodes comparées.

Les poids ont été choisis sur une grille de validation, à partir de cas également utilisés pour évaluer l'adaptation. Les gains constatés sur cette population peuvent donc être optimistes.

Sources :

- [Documentation E3](../models/new/README.md).
- [Expérience Chronos-2 adapté v2](../../reports/experiments/E3-chronos-adapted-v2.md).

### 7.5. Prévisions archivées

L'option **Proposer les prévisions archivées** permet d'accéder aux résultats déjà calculés par E3.

Les archives sont situées dans :

```text
data/prediction_results/EXP-E3/
```

Selon les fichiers présents et le cas sélectionné, elles permettent de consulter :

- Chronos-2 gelé.
- Chronos-2 adapté v1.
- Chronos-2 adapté v2.
- TimesFM 2.5 gelé.
- TimesFM 2.5 adapté v2.
- Certaines prévisions du MLP d'E2 sur les nouveaux sites.

L'ouverture d'une prévision archivée ne relance pas le calcul du modèle.

Elle permet notamment de consulter des résultats expérimentaux sans télécharger de nouveau les poids du modèle correspondant.

Les archives ne sont proposées que pour les cas compatibles avec les fichiers disponibles et le budget fixe du compteur.

### 7.6. Choix d'une date libre

L'option **Choisir une date libre** permet de construire un cas technique lorsque l'utilisateur souhaite étudier une date en dehors du catalogue proposé.

Le budget fixe du compteur reste inchangé.

Les dates accessibles sont déterminées à partir de l'historique disponible et du délai de publication.

Un cas technique ne modifie pas les cas officiels d'évaluation E4.

## 8. Gestion de l'information disponible

L'application respecte le principe selon lequel une prévision ne doit utiliser que les informations disponibles à son origine.

Le délai simulé de publication est défini dans `config/project.yaml` et vaut 24 heures par défaut.

Pour les nouveaux sites, l'historique autorisé est en outre limité au budget local associé au cas.


## 9. Visualisation et interprétation des résultats

Après le calcul, l'application présente quatre indicateurs principaux :

| Indicateur | Signification |
| --- | --- |
| Heures prédites | Nombre d'heures disposant d'une prévision valide sur 24 |
| Heures en repli | Nombre d'heures prédites par une méthode de secours |
| MAE | Erreur absolue moyenne du cas individuel |
| Temps de calcul | Durée de calcul disponible pour la méthode |

### 9.1. Graphique des prévisions

Le graphique permet de comparer les prévisions horaires aux observations réelles lorsqu'elles sont disponibles.

Les méthodes comparées sont représentées par des courbes distinctes.

Les statuts horaires sont représentés visuellement :

| Représentation | Signification |
| --- | --- |
| Courbe avec points | Prévisions valides |
| Losanges orange | Prévisions obtenues par repli |
| Croix rouges | Heures sans prévision valide |
| Courbe violette | Observations réelles évaluables |

Les infobulles permettent de consulter l'heure, la valeur disponible, le statut, la méthode effective et la raison du repli ou de l'indisponibilité.

### 9.2. MAE locale

La MAE du cas individuel est calculée sur les seules heures disposant d'une prévision valide et d'une observation évaluable.
Lorsque aucune heure ne peut être comparée, aucune MAE numérique n'est inventée.

La MAE affichée dans cette partie de l'application est une mesure locale, spécifique au compteur et à la date sélectionnés.

Elle ne doit pas être confondue avec la MAE macro officielle fournie par E4.

### 9.3. Tableau des prévisions

Le tableau horaire présente notamment :

- L'heure cible.
- La valeur prédite.
- Le statut de la prévision.
- La méthode effectivement utilisée.
- La raison du repli ou de l'indisponibilité.

Les métadonnées permettent de distinguer la méthode demandée du moteur ayant réellement produit chaque valeur.

## 10. Historique, données manquantes et contexte

Le parcours individuel comporte quatre sous-onglets.

| Sous-onglet | Contenu |
| --- | --- |
| Prévision | Graphiques, indicateurs, erreurs horaires et tableau des prévisions |
| Historique disponible | Historique autorisé avant l'origine de la prévision |
| Données manquantes | Disponibilité et qualité des comptages |
| Contexte E1 | Informations contextuelles connues à l'origine |

### 10.1. Historique disponible

L'historique affiché correspond aux données autorisées pour le cas sélectionné.
Pour un nouveau site, cet historique est limité au budget local.

Cela permet de visualiser les informations dont dispose le modèle avant de réaliser la prévision.

### 10.2. Données manquantes

Cette visualisation distingue notamment :

- Les mesures réelles évaluables.
- Les valeurs estimées ou imputées par E1.
- Les mesures non évaluables.
- Les heures sans valeur disponible.

Un véritable zéro observé n'est pas assimilé à une absence de données.


### 10.3. Contexte E1

L'application permet de consulter les informations contextuelles disponibles pour le cas :

- Calendrier.
- Jours fériés.
- Vacances scolaires.
- Grèves de transport.
- Informations météorologiques disponibles.

Les informations utilisées par les modèles doivent respecter les règles de disponibilité définies par le protocole.

## 11. Évaluation officielle E4

L'onglet **Évaluation officielle E4** permet de consulter les résultats globaux fournis par E4.

### 11.1. Sources des résultats

Les fichiers exploités se trouvent dans :

```text
data/evaluation/proto-v1/EXP-E2/
data/evaluation/proto-v1/EXP-E3/
```

Pour chaque équipe, l'application utilise notamment :

| Fichier | Contenu |
| --- | --- |
| `scores.csv` | Métriques officielles |
| `coverage.csv` | Couverture des méthodes et statuts des cas |
| `scoring_manifest.json` | Provenance et paramètres d'évaluation |

Le module `evaluation_service.py` charge et contrôle ces fichiers.

Le module `dashboard/comparison.py` présente les résultats sans réimplémenter le calcul des métriques officielles.

### 11.2. Filtrage des budgets E3

Pour les nouveaux sites, l'utilisateur peut consulter les résultats officiels correspondant aux budgets de 24, 72 ou 168 heures.

Ce sélecteur concerne uniquement les évaluations globales E4.

Il ne modifie pas le budget fixe du compteur utilisé dans le parcours individuel E3.

## 12. Exports des résultats

L'application propose deux mécanismes d'export.

### 12.1. Export du cas

Le bouton **Télécharger cases.csv** permet de récupérer les paramètres du cas sélectionné.

Il contient notamment :

- Identifiant du cas.
- Identifiant du compteur.
- Origine de la prévision.
- Scénario.
- Rôle spatial.
- Protocole.
- Instantané de données.
- Budget local et bornes du support, pour E3.

### 12.2. Export de l'étude

Le bouton **Télécharger l'étude (.zip)** permet de récupérer les résultats de l'étude.

| Fichier | Contenu | Disponibilité |
| --- | --- | --- |
| `cases.csv` | Description du cas | Toujours |
| `forecasts.csv` | Prévisions et métadonnées horaires | Toujours |
| `manifest.json` | Provenance, méthode, couverture et évaluation locale disponible | Toujours |
| `case_runs.csv` | Informations d'exécution et coûts | Si disponibles |
| `observations.csv` | Observations cibles | Après révélation |
| `errors.csv` | Erreurs horaires | Après révélation |

Le manifeste précise notamment :

- La source de la prévision.
- L'identifiant de la méthode.
- Le délai de publication.
- Le nombre d'heures prévues.
- La répartition des statuts.
- La MAE locale lorsqu'elle est disponible.
- Le nombre d'heures comparées.
- Les informations relatives aux méthodes alternatives lorsqu'une comparaison est réalisée.

Dans la version actuelle, la MAE locale est intégrée au manifeste. Le fichier `scores.csv` des évaluations officielles E4 reste disponible dans le répertoire d'évaluation du projet.

## 13. Architecture technique

L'application est organisée autour d'une interface Streamlit, d'une couche de service et de modules spécialisés.

```mermaid
flowchart TD
    USER[Utilisateur] --> APP[Interface Streamlit E5]

    E1[(Données E1)] --> APP
    E4[(Cas et résultats E4)] --> APP

    APP --> S[Service de prévision]

    S --> R{Rôle spatial du cas}
    R -->|Site connu| E2[Modèles E2]
    R -->|Nouveau site| E3[Modèles E3]

    E2 --> V[Validation des prévisions]
    E3 --> V

    V --> D[Graphiques et diagnostics]
    V --> L[Évaluation locale]
    L --> D
    D --> X[Export CSV et ZIP]

    E4 --> ES[Service de chargement E4]
    ES --> C[Comparaison officielle E4]
```

### 13.1. Organisation des fichiers

```text
src/app/
├── streamlit_app.py
├── service.py
├── v1_service.py
├── evaluation_service.py
├── export.py
├── prediction_validation.py
├── prediction_csv_validation.py
├── generate_app_cases.py
├── cases-app.csv
├── assets/
│   └── paris.png
├── dashboard/
│   ├── forecast_case.py
│   ├── case_errors.py
│   ├── coverage.py
│   ├── comparison.py
│   └── README.md
└── README.md
```


### 13.2. Responsabilités des composants

| Fichier | Responsabilité |
| --- | --- |
| `streamlit_app.py` | Interface, carte, navigation et orchestration |
| `service.py` | Routage, exécution des méthodes et validation des prévisions |
| `v1_service.py` | Lecture des données, fonctions communes et évaluation locale |
| `evaluation_service.py` | Chargement et validation des résultats officiels E4 |
| `export.py` | Construction des exports |
| `generate_app_cases.py` | Génération du catalogue E3 à budgets fixes |
| `cases-app.csv` | Cas sélectionnés pour le parcours E3 |
| `prediction_validation.py` | Contrôles de conformité des prévisions |
| `prediction_csv_validation.py` | Validation des fichiers CSV de prévisions |
| `forecast_case.py` | Graphiques de prévision et statuts horaires |
| `case_errors.py` | Visualisation des erreurs signées |
| `coverage.py` | Disponibilité et qualité de l'historique |
| `comparison.py` | Présentation des évaluations officielles E4 |

### 13.3. Routage des modèles

Le moteur de prévision dépend du rôle spatial du cas.

| Rôle | Scénario | Moteur |
| --- | --- | --- |
| `S_train` | `known_site` | E2 |
| `S_dev_new` | `new_site` | E3 |
| `S_test_new` | `new_site` | E3 |

Le service réutilise les interfaces de prévision des équipes responsables.

Les prévisions retournées sont contrôlées avant leur utilisation dans l'interface ou leur export.

### 13.4. Gestion du cache

Streamlit utilise des mécanismes de cache pour limiter les lectures et traitements répétés.

Les éléments mis en cache comprennent notamment :

- L'inventaire des compteurs.
- L'historique du compteur sélectionné.
- Les cas officiels.
- Le contexte.
- Les prévisions archivées.
- Les résultats officiels E4.

Les signatures de fichiers, fondées notamment sur leur taille et leur date de modification, participent à l'invalidation du cache lorsque les ressources sont actualisées.

Le changement de compteur invalide le résultat individuel précédemment sélectionné.

L'utilisateur peut relancer un calcul à partir du bouton de prévision.


## 14. Parcours de démonstration reproductibles

Les exemples suivants correspondent à des contrôles réalisés pendant l'intégration de l'application sur l'instantané `hist-20261117`.

Ils permettent d'illustrer les principaux comportements du système.

### Démonstration 1 - Site connu, prévision réussie

| Paramètre | Valeur |
| --- | --- |
| Périmètre | Sites connus |
| Compteur | 10 avenue de la Grande Armée — SE-NO |
| Identifiant | `100044494-353504987` |
| Date | 31/08/2026 |
| Méthode | HGB |

Résultat observé :

- 24 heures prédites sur 24.
- Aucun repli.
- 24 heures comparées.
- MAE locale : 14,2 vélos/h.

Ce cas permet de présenter le fonctionnement normal du modèle, les observations réelles, les erreurs horaires et les exports.

### Démonstration 2 - Intégration des MLP

Utiliser le même compteur et la même date que dans la démonstration précédente.

| Méthode | Heures prédites | Replis | MAE locale observée |
| --- | ---: | ---: | ---: |
| HGB | 24/24 | 0 | 14,2 |
| MLP A | 24/24 | 0 | 19,8 |
| MLP B | 24/24 | 0 | 19,9 |

Les trois méthodes peuvent être sélectionnées individuellement.

Ces résultats vérifient leur intégration et leur exécution sur un même cas. Ils ne permettent pas de conclure à un classement global des modèles.

### Démonstration 3 - Refus du modèle et repli

| Paramètre | Valeur |
| --- | --- |
| Compteur | 10 avenue de la Grande Armée — SE-NO |
| Identifiant | `100044494-353504987` |
| Date | 15/06/2026 |
| Méthode | HGB |

La date est antérieure à la coupure d'apprentissage du HGB.

Résultat observé :

- Refus de la méthode principale.
- 24 heures prédites par repli.
- MAE locale : 9,1 vélos/h.
- Avertissement affiché.
- Losanges orange sur le graphique.
- Raisons du repli accessibles.

MLP A et MLP B ont également été vérifiés sur ce cas, avec un repli complet.

### Démonstration 4 - Prévision incomplète

| Paramètre | Valeur |
| --- | --- |
| Compteur | 10 avenue de la Grande Armée — SE-NO |
| Identifiant | `100044494-353504987` |
| Date | 09/01/2025 |
| Méthode | HGB |

Résultat observé :

- 13 heures prédites par repli.
- 11 heures indisponibles.
- 13 heures comparables.
- MAE locale : 13,2 vélos/h.
- Avertissement de prévision incomplète.

Ce cas illustre la distinction entre une prévision de secours et une heure pour laquelle aucune valeur ne peut être produite.

Les heures indisponibles sont représentées par des croix rouges, sans être assimilées à des prévisions nulles.

### Démonstration 5 - Nouveau site et adaptation

| Paramètre | Valeur |
| --- | --- |
| Périmètre | Nouveaux sites |
| Compteur | Voie Georges Pompidou — NE-SO |
| Identifiant | `100042374-110042374` |
| Date | 01/07/2026 |
| Budget fixe | 72 heures |
| Méthode | Comparer Chronos-2 avant et après adaptation |

Pour tester le calcul à la demande, ne pas sélectionner une prévision archivée.

Résultat observé :

| Méthode | Heures prédites | Replis | MAE locale |
| --- | ---: | ---: | ---: |
| Chronos-2 gelé | 24/24 | 0 | 13,50 |
| Chronos-2 adapté v2 | 24/24 | 0 | 12,16 |

Les deux méthodes utilisent le même historique local.

Sur ce cas particulier, l'adaptation réduit la MAE. Ce résultat ne constitue pas à lui seul une preuve de gain généralisable.

### Démonstration 6 - Évaluation officielle E4

1. Sélectionner le périmètre Tout le réseau.
2. Ouvrir l'onglet Évaluation officielle E4.
3. Consulter les résultats E2.
4. Sélectionner la population `common_complete`.
5. Consulter les résultats E3.
6. Comparer les budgets disponibles.
7. Examiner les scores, la couverture et la provenance.

Ce parcours illustre l'intégration des résultats globaux, indépendamment des prévisions individuelles.

## 15. Tests et validation

### 15.1. Tests automatisés

Depuis la racine du projet, installer l'environnement complet :

```bash
./run.sh setup --group dl
```

Lancer tous les tests :

```bash
./run.sh test
```

Lancer les principaux tests concernant E5 :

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


### 15.2. Vérifications de qualité du code

```bash
./run.sh check
```

Il est également possible d'exécuter séparément les vérifications :

```bash
uv lock --check
uv run --locked --no-sync ruff check src tests
uv run --locked --no-sync ruff format --check src tests
```

### 15.3. Résultats documentés

Une campagne de validation de l'application a été réalisée sur le commit :

```text
2254614f34c86029363c2af95308c1b8a306ce84
```

| Contrôle | Résultat consigné |
| --- | --- |
| Tests automatisés du dépôt | 570 réussis |
| Sous-tests | 2 réussis |
| Ruff lint | Aucune erreur |
| Vérification du verrouillage uv | Cohérente |
| Fichiers correctement formatés | 91 |
| Fichiers signalés à reformater | 11 |

Ces résultats concernent précisément la version testée.


## 16. Contributions de l'équipe E5

Les travaux de l'équipe s'articulent autour des axes suivants :

| Axe | Contribution |
| --- | --- |
| Interface et navigation | Application Streamlit, carte, sélection et organisation des onglets |
| Intégration E2 | HGB, références hebdomadaires, MLP A et MLP B |
| Intégration E3 | Chronos-2, adaptation, archives, dates libres et budgets fixes |
| Intégration E4 | Chargement, comparaison et visualisation des scores officiels |
| Visualisations | Historique, prévisions, erreurs, couverture et statuts horaires |
| Fiabilité | Contrôle des résultats, messages de repli et diagnostic des échecs |
| Tests | Contrôles automatisés et parcours de validation |
| Documentation | Guides utilisateur, architecture, rapport et démonstrations |
| Exports | Téléchargement des cas, prévisions et métadonnées |

Les principales étapes de l'intégration sont traçables dans les pull requests :

| Pull request | Contribution |
| --- | --- |
| [PR #52](https://github.com/SandraOub20/ParisPulse/pull/52) | Intégration E3 et budgets fixes |
| [PR #58](https://github.com/SandraOub20/ParisPulse/pull/58) | Visualisations des prévisions, replis et erreurs |
| [PR #59](https://github.com/SandraOub20/ParisPulse/pull/59) | Intégration de l'évaluation officielle E4 |
| [PR #60](https://github.com/SandraOub20/ParisPulse/pull/60) | Intégration MLP A et MLP B |
| [PR #61](https://github.com/SandraOub20/ParisPulse/pull/61) | Harmonisation finale de l'interface |

Un travail expérimental complémentaire de fiabilisation et d'amélioration des exports est conservé dans la branche [Team5-fiabilité](https://github.com/SandraOub20/ParisPulse/tree/Team5-fiabilit%C3%A9).

Les contributions individuelles et leurs justifications sont détaillées dans [reports/individual/](../../reports/individual/).

## 17. Limites et points de vigilance

### Limites scientifiques

- Les gains de l'adaptation v2 de Chronos-2 peuvent être optimistes, puisque les poids ont été choisis sur des cas également utilisés pour son évaluation.
- Les scores locaux ne permettent pas de conclure aux performances globales des modèles.
- Le MLP B reste expérimental et ne possède pas de ligne dédiée dans les scores officiels E4 de validation actuellement livrés.
- Les résultats du test final doivent être distingués des résultats de validation.

### Limites techniques

- Les modèles HGB et MLP peuvent refuser certains cas hors de leur domaine de support.
- Une référence de repli peut elle-même échouer lorsque les données nécessaires sont absentes.
- Le calcul de la MAE est impossible lorsque aucune observation cible n'est évaluable.
- Les prévisions archivées sont limitées aux cas réellement présents dans les fichiers fournis.
- Le téléchargement initial des poids Chronos-2 nécessite une connexion Internet.
- Le fond de carte OpenStreetMap dépend d'un accès réseau.
- Certains anciens modules restent présents pour conserver l'historique du développement.
- Des écarts de formatage Ruff subsistent dans la version de validation documentée.

### Cas particulier d'un compteur sans mesures récentes

Un signalement concerne le compteur `100036718-104036718`, situé au 39 quai François Mauriac, dont la dernière journée mesurée a été identifiée comme le 5 juillet 2026 lors des contrôles.

Une prévision HGB au 31 août 2026 aurait été obtenue en dehors du parcours interactif.

Dans l'application, les dates postérieures à la dernière mesure sont désactivées. Le cas signalé n'a donc pas été reproduit depuis l'interface.

Le comportement du modèle hors de cette plage doit être examiné avec E2, et le statut du compteur doit être confirmé avec E1.

Le calendrier n'a pas été modifié pour contourner cette restriction.


## 18. Conclusion

Notre équipe E5 fournit une application intégrée permettant de réunir les contributions des quatre autres équipes au sein d'un parcours interactif commun.

ParisPulse permet d'explorer le réseau cyclable parisien, d'exécuter les modèles de prévision sur les sites connus et nouveaux, de visualiser les résultats et leurs limites, de consulter les évaluations officielles et d'exporter les études.

L'application distingue explicitement les prévisions principales, les méthodes de secours, les heures indisponibles et les observations non évaluables.

L'objectif est de rendre les résultats scientifiques du projet accessibles, interprétables et reproductibles, sans masquer les limites des données ni les échecs des modèles.

---
