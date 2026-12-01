# Journal individuel – ParisPulse

**Étudiante :** Lynn  
**Équipe :** E5 Application  
**Période :** Novembre 2026  
**Outils :** Python, Streamlit, Pandas, Plotly, Git, GitHub, Pytest, Ruff et uv.

---

## 1. Présentation de ma contribution

Ma contribution au sein de l'équipe E5 a porté sur le développement et l'amélioration de l'interface de l'application ParisPulse, l'intégration des visualisations et des résultats d'évaluation, ainsi que la validation de la version finale de l'application.

J'ai également participé à la documentation en actualisant le fichier `src/app/README.md`.

Mon travail s'est organisé autour de quatre axes :

1. Développement initial des visualisations des prévisions et des erreurs.
2. Travail sur l'intégration et l'affichage des résultats d'évaluation E2/E3 et vérification de l'interface E4.
3. Validation manuelle et automatisée de l'application.
4. Actualisation de la documentation et contribution au dépôt GitHub.

## 2. Développement des visualisations

### 2.1 Objectif

L'objectif était d'améliorer la présentation des prévisions et de permettre aux utilisateurs de mieux comprendre les résultats obtenus par les différents modèles.

### 2.2 Travail réalisé

J'ai travaillé sur une première version des visualisations dans la branche `Team5-VF-visualisations`.

Mes contributions ont notamment concerné :

- La représentation graphique des prévisions horaires.
- La comparaison entre les prévisions et les mesures réelles.
- La visualisation des erreurs et des résidus horaires.
- La distinction entre les prévisions directes et celles obtenues par une méthode de secours (*fallback*).
- L'affichage des informations expliquant les méthodes de prévision utilisées.
- L'intégration de ces visualisations dans l'interface Streamlit.

Les principaux fichiers concernés étaient `src/app/dashboard/forecast_case.py`, `src/app/streamlit_app.py` et `src/app/service.py`.

### 2.3 Vérifications effectuées

J'ai lancé l'application Streamlit localement pour vérifier l'affichage des graphiques et des résultats.

J'ai également rencontré et corrigé un problème de placement du code entre `service.py` et `v1_service.py`.

J'ai ensuite exécuté les tests ciblés :

```bash
uv run --locked pytest tests/test_dashboard_coverage.py tests/test_v2_service.py -q
```

**Résultat : 13 tests réussis.**

J'ai également vérifié les contrôles Ruff sur les fichiers concernés.

### 2.4 Historique Git

Cette première contribution a été développée sur la branche `Team5-VF-visualisations`, avec notamment les commits suivants :

| Commit | Contribution |
|---|---|
| `97030f6` | Amélioration des visualisations et des diagnostics de prévision |
| `1c6246d` | Première intégration des résultats d'évaluation E2/E3 dans le tableau de bord |

Cette branche a ensuite fortement divergé de la version récente de `dev`. Je n'ai donc pas proposé de fusionner cette ancienne version afin d'éviter de réintroduire des modifications dépassées.

Ces premiers travaux constituent une contribution de développement et d'exploration. La validation finale a ensuite été réalisée sur une version récente de `dev`.

## 3. Travail sur l'intégration et l'affichage des évaluations

### 3.1 Objectif

L'objectif était de permettre à l'utilisateur de consulter les résultats des différentes méthodes de prévision et de mieux comprendre leurs performances.

### 3.2 Travail réalisé

J'ai travaillé sur une première version de l'affichage des résultats E2/E3 dans le tableau de bord.

J'ai ensuite vérifié l'interface d'évaluation officielle E4 dans la version de l'application disponible sur `dev`.

Les éléments contrôlés étaient :

- La sélection des expériences E2 et E3.
- Les méthodes et variantes affichées.
- Les populations de comparaison `self` et `common_complete`.
- Les budgets de 24 h, 72 h et 168 h pour E3.
- Les tableaux de métriques.
- Les graphiques de comparaison des MAE.
- Les tableaux de couverture.
- Les informations relatives à la provenance des évaluations.

### 3.3 Analyse

J'ai vérifié que l'application distinguait les résultats d'un cas individuel des résultats calculés sur une population de comparaison.

La population `common_complete` permet de comparer les méthodes sur les mêmes cas complets, tandis que `self` utilise les cas évaluables propres à chaque méthode.

Cette distinction est importante pour éviter de tirer des conclusions incorrectes à partir de populations différentes.

La version finale du tableau de bord E4 ayant évolué après mon premier travail exploratoire, j'ai vérifié la version intégrée dans `dev` plutôt que de réutiliser mon ancienne branche.

## 4. Validation manuelle de l'application finale

### 4.1 Objectif et environnement

L'objectif de cette étape était de vérifier le fonctionnement de ParisPulse dans différents scénarios et d'identifier les limites devant être documentées.

J'ai lancé l'application ParisPulse V2 localement sous Windows avec le jeu de données `hist-20261117`.

### 4.2 Fonctionnalités testées

J'ai parcouru les principales fonctionnalités de l'application :

- Sélection des périmètres : sites connus, nouveaux sites et tout le réseau.
- Carte interactive et sélection des compteurs.
- Prévisions horaires et comparaison avec les observations.
- Consultation de l'historique disponible.
- Affichage des données manquantes et des estimations E1.
- Consultation du contexte E1 : calendrier et informations météorologiques.
- Évaluation officielle E4 pour E2 et E3.
- Budgets locaux de 24 h, 72 h et 168 h.
- Export des résultats au format ZIP.

### 4.3 Cas de test réalisés

| Cas testé | Situation | Résultat observé |
|---|---|---|
| Site connu – HGB | 10 avenue de la Grande Armée, SE-NO, 31/08/2026 | 24 heures prévues, aucun repli, MAE de 14,2 vélos/h |
| Site connu – MLP A | Même compteur, 31/08/2026 | 24 heures prévues, aucun repli, MAE de 19,8 vélos/h |
| Site connu – MLP B | Même compteur, 31/08/2026 | 24 heures prévues, aucun repli, MAE de 19,9 vélos/h |
| Date antérieure à l'apprentissage | Même compteur, 15/06/2026, HGB | 24 heures fournies par la référence hebdomadaire, avec avertissement, MAE de 9,1 vélos/h |
| Historique ancien et incomplet | Même compteur, 09/01/2025, HGB | 13 heures prévues sur 24, 13 heures avec repli et 11 heures indisponibles, MAE de 13,2 vélos/h |
| Nouveau site – Chronos-2 gelé | 27 boulevard Davout, N-S, 01/07/2026, budget 168 h | 24 heures prévues, aucun repli, MAE de 6,0 vélos/h |

### 4.4 Analyse des résultats

Ces essais m'ont permis de vérifier plusieurs comportements importants :

- Les prévisions de secours sont identifiées comme telles.
- Les heures indisponibles sont distinguées des heures prédites.
- Les heures sans prévision ne sont pas représentées comme des prédictions nulles.
- Les avertissements expliquent les situations dans lesquelles le modèle ne peut pas produire directement une prévision.
- L'utilisateur peut consulter les valeurs horaires et leur provenance.

Ces vérifications ont permis de tester l'application au-delà du scénario idéal, notamment en présence de données incomplètes ou de restrictions liées aux modèles.

## 5. Vérification des dates et des limites de prévision

Pendant les tests, j'ai observé plusieurs dates grisées dans le calendrier.

Après discussion avec Sandra, il a été confirmé que ce comportement était volontaire : le calendrier limite les dates disponibles à la dernière journée comportant des mesures réelles pour le compteur sélectionné.

J'ai également identifié un cas particulier concernant le compteur situé au **39 quai François Mauriac**.

Un comportement du HGB produisant une prévision au 31/08/2026 alors que le compteur ne disposait plus de mesures récentes depuis le 5 juillet a été signalé.

Après discussion avec Sandra, il a été décidé de documenter ce comportement comme une limite du projet, sans modifier le code à ce stade.

La confirmation du statut du compteur relève de E1, tandis que le comportement du modèle doit être discuté avec E2.

**Décision :** conserver cet exemple dans la documentation des limites du projet plutôt que de réaliser une correction non coordonnée à la fin du développement.

## 6. Vérification des données et des exports

J'ai parcouru les onglets consacrés à l'historique, aux données manquantes et au contexte E1.

J'ai vérifié l'affichage :

- Des mesures historiques.
- Des heures estimées.
- Des informations météorologiques.
- Des événements du calendrier.

J'ai également testé le téléchargement et l'ouverture de l'export ZIP d'une étude.

L'archive contenait les fichiers suivants :

| Fichier | Contenu |
|---|---|
| `case_runs.csv` | Informations sur les exécutions des cas |
| `cases.csv` | Description des cas étudiés |
| `errors.csv` | Erreurs de prévision |
| `forecasts.csv` | Résultats des prévisions |
| `manifest.json` | Informations de provenance |
| `observations.csv` | Observations utilisées pour la comparaison |

Cette vérification m'a permis de contrôler que l'export regroupait les informations nécessaires pour consulter les cas exécutés, les prévisions, les erreurs, les observations et leur provenance.

## 7. Validation automatisée et contrôles qualité

### 7.1 Version testée

La validation automatisée a été réalisée sur la version de `dev` identifiée par le commit :

`2254614f34c86029363c2af95308c1b8a306ce84`

**Environnement utilisé :**

- Windows PowerShell.
- Python 3.11.4.
- uv 0.13.8.

### 7.2 Résultats des contrôles

| Contrôle | Résultat |
|---|---|
| `uv run --locked --no-sync pytest -q` | 570 tests réussis et 2 sous-tests réussis |
| `uv run --locked --no-sync ruff check src tests` | Toutes les vérifications réussies |
| `uv lock --check` | Verrouillage cohérent |
| `git diff --check` | Aucune erreur d'espacement détectée |
| `uv run --locked --no-sync ruff format --check src tests` | 91 fichiers déjà formatés, 11 fichiers à reformater |

Le contrôle de formatage a donc signalé des écarts dans 11 fichiers.

Je n'ai pas lancé de reformatage global afin de ne pas modifier les contributions des autres membres sans coordination.

Les résultats de ces contrôles correspondent au commit testé indiqué ci-dessus.

## 8. Documentation et contribution GitHub

### 8.1 Actualisation du README de l'application

À la demande de Sandra, j'ai actualisé le fichier `src/app/README.md` afin de documenter l'application dans son état final.

La documentation présente notamment :

- Le lancement et l'utilisation de l'application.
- Les parcours utilisateurs.
- Les méthodes de prévision disponibles.
- Les intégrations E1, E2, E3 et E4.
- Les mécanismes de repli et les limites connues.
- Les fonctionnalités d'export.

### 8.2 Procédure GitHub

Pour intégrer cette contribution, j'ai suivi les étapes suivantes :

1. Création de la branche `Team5-VF-tests` à partir de la version récente de `dev`.
2. Modification du seul fichier `src/app/README.md`.
3. Création du commit `613d72b`.
4. Envoi de la branche sur GitHub.
5. Création de la Pull Request nº 67.
6. Vérification du fichier modifié et fusion dans `dev`.

La fusion a produit le commit `41836b9`.

J'ai ensuite synchronisé ma branche locale `dev` avec GitHub à l'aide de :

```bash
git pull --ff-only origin dev
```

La Pull Request ne contenait que le fichier `src/app/README.md`.

## 9. Bilan personnel et compétences acquises

Ma contribution à l'équipe E5 ne s'est pas limitée à la validation finale.

J'ai d'abord participé au développement des visualisations et à une première version de l'affichage des résultats d'évaluation. J'ai ensuite vérifié l'évolution de ces fonctionnalités dans la version finale de l'application et réalisé une validation plus complète.

La partie la plus importante de mon travail de validation a été de tester des situations qui ne correspondent pas uniquement au scénario idéal : dates antérieures à l'apprentissage, données incomplètes, recours à des méthodes de secours et indisponibilité de certaines heures.

J'ai retenu qu'une application de prévision doit expliquer non seulement les valeurs produites, mais aussi les situations dans lesquelles le modèle refuse de répondre ou utilise une méthode de secours.

J'ai également amélioré ma pratique de Git et GitHub, notamment :

- La création et la gestion de branches.
- La sélection précise des fichiers à committer.
- L'ouverture et le suivi de Pull Requests.
- La vérification des différences avant un commit.
- La synchronisation d'une branche locale avec `dev`.
- La fusion contrôlée des contributions.

Sur le plan scientifique, une MAE faible ne suffit pas à caractériser une bonne méthode. Il faut également examiner la couverture, les refus, les replis, les conditions d'évaluation et la comparabilité des résultats.

## 10. Limites et travail restant

Les essais réalisés couvrent plusieurs scénarios représentatifs, mais ne constituent pas une vérification exhaustive de tous les compteurs et de toutes les dates.

Les points suivants restent à considérer :

- L'installation sur le poste d'un autre membre de l'équipe reste à confirmer et à consigner.
- Le cas du compteur du quai François Mauriac doit rester documenté comme une limite à examiner avec E1 et E2.
- Les écarts de formatage détectés dans 11 fichiers n'ont pas fait l'objet d'un reformatage global, afin de préserver les contributions des autres équipes.

### Conclusion

Ma contribution finale a principalement porté sur les visualisations, le travail initial sur l'affichage des résultats d'évaluation, la validation de l'application, la documentation du README et la remontée des limites observées.

Cette expérience m'a permis de participer à différentes étapes du développement d'une application de data science, depuis la présentation des prévisions jusqu'à leur validation et à la documentation de leur fonctionnement.
