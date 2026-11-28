# Journal individuel - ParisPulse

- **Étudiante :** Lynn
- **Équipe :** E5 - Application
- **Période :** Novembre 2026
- **Outils :** Python, Streamlit, Pandas, Plotly, Git, GitHub, Pytest, Ruff et uv.

## 1. Mission et responsabilité

Ma contribution au sein de l'équipe E5 a porté sur le développement et l'amélioration de l'interface de l'application ParisPulse, l'intégration des visualisations et des résultats d'évaluation, puis la validation finale de l'application.

J'ai également participé à la documentation de l'application en actualisant `src/app/README.md`.

Mon travail s'est organisé en trois grandes étapes :
- Développement et amélioration des visualisations.
- Travail sur l'affichage des résultats d'évaluation E2/E3 et vérification de leur intégration.
- Validation manuelle et automatisée de la version finale, puis documentation.

## 2. Première contribution : visualisation des prévisions et des erreurs

**Objectif**

Améliorer la manière dont l'application présente les prévisions et permet de comprendre les résultats obtenus par les modèles.

**Travail réalisé**

J'ai travaillé sur une première version des visualisations dans la branche `Team5-VF-visualisations`.

Mes travaux ont notamment porté sur :
- La représentation graphique des prévisions horaires.
- La comparaison entre les prévisions et les mesures réelles.
- La visualisation des erreurs horaires.
- La distinction entre les prévisions directes et les prévisions obtenues par une méthode de secours.
- L'affichage des informations associées aux méthodes de prévision.

J'ai également travaillé sur le raccordement de ces visualisations aux services de l'application, notamment dans `service.py` et `streamlit_app.py`.

**Contrôles effectués**

J'ai lancé l'application Streamlit localement et vérifié l'affichage des graphiques et des résultats.

J'ai également rencontré et corrigé un problème de placement du code entre `service.py` et `v1_service.py`, puis exécuté les tests ciblés :

`uv run --locked pytest tests/test_dashboard_coverage.py tests/test_v2_service.py -q`

Résultat : **13 tests réussis**.

J'ai aussi vérifié les contrôles Ruff sur les fichiers concernés.

**Gestion de la branche**

Cette première version a été développée sur `Team5-VF-visualisations`, avec notamment les commits :
- `97030f6` : visualisations.
- `1c6246d` : première intégration de résultats d'évaluation E2/E3 dans le tableau de bord.

Cette branche a ensuite divergé fortement de la version récente de `dev`. Je n'ai donc pas proposé de fusion de cette ancienne version afin d'éviter de réintroduire des modifications dépassées.

Les travaux de cette première étape constituent une contribution de développement et d'exploration, tandis que la validation finale a été réalisée sur la version récente de `dev`.

## 3. Travail sur l'intégration et l'affichage des évaluations E4

**Objectif**

Permettre à l'utilisateur de consulter et de comparer les résultats des différentes méthodes de prévision.

**Travail réalisé**

J'ai travaillé sur une première version de l'affichage des résultats E2/E3 et sur leur présentation dans le tableau de bord.

J'ai ensuite vérifié l'interface d'évaluation officielle E4 dans la version de l'application disponible sur `dev`.

J'ai contrôlé :
- La sélection des expériences E2 et E3.
- Les méthodes et variantes affichées.
- Les populations de comparaison `self` et `common_complete`.
- Les budgets de 24 h, 72 h et 168 h pour E3.
- Les tableaux de métriques.
- Les graphiques de comparaison des MAE.
- Les tableaux de couverture.
- Les informations de provenance des évaluations.

**Analyse**

J'ai vérifié que l'application distinguait les résultats d'un cas individuel des résultats calculés sur une population de comparaison.

La comparaison `common_complete` permet de comparer les méthodes sur les mêmes cas complets. La population `self` utilise les cas évaluables propres à chaque méthode.

Cette distinction est importante pour éviter de tirer des conclusions incorrectes à partir de populations différentes.

La version finale du tableau de bord E4 a évolué après mon premier travail exploratoire. J'ai donc vérifié la version intégrée dans `dev` plutôt que de réutiliser mon ancienne branche.

## 4. Validation manuelle de l'application finale

**Objectif**

Vérifier le fonctionnement de l'application dans différents scénarios et identifier les limites qui doivent être documentées.

J'ai lancé l'application ParisPulse V2 localement sous Windows avec le jeu de données `hist-20261117`.

**Fonctionnalités parcourues**

- Sélection des périmètres : sites connus, nouveaux sites et tout le réseau.
- Carte interactive et sélection des compteurs.
- Prévisions horaires et comparaison avec les observations.
- Historique disponible.
- Données manquantes et estimations E1.
- Contexte E1 : calendrier et informations météorologiques.
- Évaluation officielle E4 pour E2 et E3.
- Budgets locaux de 24 h, 72 h et 168 h.
- Export des résultats au format ZIP.

**Cas de test réalisés**

| Cas | Situation testée | Résultat observé |
|---|---|---|
| Site connu | 10 avenue de la Grande Armée, SE-NO, 31/08/2026, HGB | 24 heures prévues, aucun repli, MAE de 14,2 vélos/h |
| Site connu | Même compteur, 31/08/2026, MLP A | 24 heures prévues, aucun repli, MAE de 19,8 vélos/h |
| Site connu | Même compteur, 31/08/2026, MLP B | 24 heures prévues, aucun repli, MAE de 19,9 vélos/h |
| Date antérieure à l'apprentissage | Même compteur, 15/06/2026, HGB | 24 heures fournies par la référence hebdomadaire, avec avertissement, MAE de 9,1 vélos/h |
| Historique ancien et incomplet | Même compteur, 09/01/2025, HGB | 13 heures prévues sur 24, 13 heures avec repli et 11 heures indisponibles, MAE de 13,2 vélos/h |
| Nouveau site | 27 boulevard Davout, N-S, 01/07/2026, Chronos-2 gelé, budget 168 h | 24 heures prévues, aucun repli, MAE de 6,0 vélos/h |

**Analyse**

Ces essais m'ont permis de vérifier que les prévisions de secours étaient identifiées comme telles et que les heures indisponibles n'étaient pas représentées comme des observations nulles.

J'ai également vérifié que les avertissements expliquaient les refus de prévision et que les utilisateurs pouvaient consulter les valeurs horaires et leur provenance.

## 5. Vérification des dates et des limites de prévision

Pendant les tests, j'ai observé plusieurs dates grisées dans le calendrier.

Après discussion avec Sandra, il a été confirmé que ce comportement était volontaire : le calendrier limite les dates disponibles à la dernière journée comportant des mesures réelles pour le compteur sélectionné.

J'ai également identifié un cas particulier concernant le compteur situé au 39 quai François Mauriac.

Le HGB produisait une prévision au 31/08/2026 alors que le compteur ne disposait plus de mesures récentes depuis le 5 juillet.

Après discussion avec Sandra, il a été décidé de documenter ce comportement comme une limite du projet, sans modifier le code à ce stade.

La confirmation du statut du compteur relève de E1, tandis que le comportement du modèle doit être discuté avec E2.

**Décision :** conserver cet exemple dans la documentation des limites du projet plutôt que de réaliser une correction non coordonnée à la fin du développement.

## 6. Vérification des données et des exports

J'ai parcouru les onglets d'historique, de données manquantes et de contexte E1.

J'ai vérifié l'affichage des mesures historiques, des heures estimées, des informations météorologiques et des événements du calendrier.

J'ai également testé l'export ZIP d'une étude.

L'archive téléchargée contenait :
- `case_runs.csv`
- `cases.csv`
- `errors.csv`
- `forecasts.csv`
- `manifest.json`
- `observations.csv`

Cela m'a permis de vérifier que l'export regroupait les informations nécessaires pour consulter les cas exécutés, les prévisions, les erreurs, les observations et les informations de provenance.

## 7. Validation automatisée et contrôles qualité

La validation automatique a été réalisée sur la version de `dev` identifiée par le commit :

`2254614f34c86029363c2af95308c1b8a306ce84`

Environnement utilisé : Windows PowerShell, Python 3.11.4 et uv 0.13.8.

**Résultats**

| Contrôle | Résultat |
|---|---|
| `uv run --locked --no-sync pytest -q` | 570 tests réussis, 2 sous-tests réussis |
| `uv run --locked --no-sync ruff check src tests` | Toutes les vérifications réussies |
| `uv lock --check` | Verrouillage cohérent |
| `git diff --check` | Aucune erreur d'espacement détectée |
| `uv run --locked --no-sync ruff format --check src tests` | 91 fichiers déjà formatés, 11 fichiers à reformater |

Le contrôle de formatage a donc signalé des écarts dans 11 fichiers. Je n'ai pas lancé de reformatage global afin de ne pas modifier les contributions des autres membres sans coordination.

## 8. Documentation de l'application et contribution GitHub

À la demande de Sandra, j'ai actualisé le fichier `src/app/README.md` pour documenter l'application dans son état final.

La documentation présente notamment :
- Le lancement et l'utilisation de l'application.
- Les parcours utilisateurs.
- Les méthodes de prévision disponibles.
- Les intégrations E1, E2, E3 et E4.
- Les mécanismes de repli et les limites connues.
- Les fonctionnalités d'export.

**Étapes GitHub**

1. Création de la branche `Team5-VF-tests` à partir de la version récente de `dev`.
2. Modification du seul fichier `src/app/README.md`.
3. Commit `613d72b`.
4. Envoi de la branche sur GitHub.
5. Création de la Pull Request nº 67.
6. Vérification du fichier modifié et fusion dans `dev`.

La fusion a produit le commit `41836b9`.

J'ai ensuite synchronisé ma branche locale `dev` avec GitHub à l'aide de `git pull --ff-only origin dev`.

Aucun autre fichier n'a été ajouté à ma Pull Request.

## 9. Analyse personnelle et bilan

Ma contribution à l'équipe E5 ne s'est pas limitée à la validation finale.

J'ai d'abord participé au développement des visualisations et à une première version de l'affichage des résultats d'évaluation. J'ai ensuite vérifié l'évolution de ces fonctionnalités dans la version finale de l'application et réalisé une validation plus complète.

La partie la plus importante de mon travail de validation a été de tester des situations qui ne correspondent pas uniquement au scénario idéal : dates antérieures à l'apprentissage, données incomplètes, recours à des méthodes de secours et indisponibilité de certaines heures.

J'ai retenu qu'une application de prévision doit expliquer non seulement les valeurs produites, mais aussi les situations dans lesquelles le modèle refuse de répondre ou utilise une méthode de secours.

J'ai également amélioré ma pratique de Git et GitHub : création de branches, sélection précise des fichiers à committer, ouverture de Pull Requests, vérification des changements et fusion contrôlée.

Sur le plan scientifique, une MAE faible ne suffit pas à caractériser une bonne méthode. Il faut également examiner la couverture, les refus, les replis, les conditions d'évaluation et la comparabilité des résultats.

## 10. Limites et travail restant

Les essais réalisés couvrent plusieurs scénarios représentatifs, mais ne constituent pas une vérification exhaustive de tous les compteurs et de toutes les dates.

L'installation sur un poste neuf d'une autre équipe reste à confirmer et à consigner.

Le cas du compteur du quai François Mauriac doit rester documenté comme une limite à examiner avec E1 et E2.

Ma contribution finale a principalement porté sur les visualisations, le travail initial sur l'affichage des résultats d'évaluation, la validation de l'application, la documentation du README et la remontée des limites observées.