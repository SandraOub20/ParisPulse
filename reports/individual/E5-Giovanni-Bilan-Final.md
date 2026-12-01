# Journal individuel — Équipe 5 (E5)

**Projet :** ParisPulse — Data Science  
**Date :** 29 novembre 2026  
**Équipe :** E5 — Application et intégration  
**Objet :** Bilan des contributions techniques, validation fonctionnelle et documentation collective

---

## 1. Contexte et objectifs

Dans le cadre du projet ParisPulse, j'ai participé au développement et à l'intégration de l'application de prévision de la fréquentation cyclable à Paris.

Mon travail a principalement porté sur la validation des résultats de prévision, l'intégration de l'évaluation officielle E4 dans l'application Streamlit, les tests automatisés et la vérification fonctionnelle de la version finale.

J'ai également contribué à la préparation du rapport collectif de l'Équipe 5 en consolidant les informations techniques, les résultats de validation et les contributions documentées des membres.

## 2. Validation des prévisions et des fichiers CSV

J'ai travaillé sur les composants de validation des prévisions afin de vérifier la conformité des résultats avec les contrats définis dans le projet.

Les contrôles concernaient notamment :

- La structure des fichiers CSV de prévision.
- Les colonnes et les informations obligatoires.
- La cohérence des identifiants et des horizons horaires.
- La validité des valeurs de prévision.
- Les statuts des prévisions et la gestion des valeurs indisponibles.

Ce travail a permis de renforcer les contrôles appliqués aux résultats transmis entre les composants du projet.

**Fichiers concernés :**
- `src/app/prediction_validation.py`
- `src/app/prediction_csv_validation.py`
- `tests/test_prediction_validation.py`
- `tests/test_prediction_csv_validation.py`

## 3. Développement et intégration de l'évaluation officielle E4

Une de mes principales contributions a été le développement des composants permettant de consulter les résultats officiels de l'Équipe 4 directement dans l'application ParisPulse.

### 3.1. Service de lecture et de validation

J'ai travaillé sur le module `src/app/evaluation_service.py`, chargé de lire et de vérifier les fichiers officiels E4.

Les contrôles portent sur les colonnes obligatoires, les valeurs numériques, les informations de provenance, les budgets historiques E3 et la cohérence des populations de comparaison.

Une attention particulière a été accordée aux valeurs manquantes, afin qu'elles ne soient pas remplacées artificiellement par zéro.

### 3.2. Tableau de bord de comparaison

J'ai développé les fonctionnalités de comparaison dans `src/app/dashboard/comparison.py`.

Le tableau de bord affiche les principales métriques officielles :

- MAE macro.
- RMSE.
- R².
- Biais.
- Couverture des prévisions.
- Nombre de cas, d'heures et de compteurs évaluables.

J'ai également intégré la distinction entre les populations `self` et `common_complete`, afin de respecter les règles de comparaison définies par E4.

### 3.3. Intégration dans Streamlit

J'ai raccordé l'évaluation officielle à l'application `src/app/streamlit_app.py`.

L'interface comporte désormais un onglet « Évaluation officielle E4 », distinct du parcours « Prévision par compteur ».

Le périmètre sélectionné permet de consulter les résultats E2 pour les sites connus, E3 pour les nouveaux sites et les deux évaluations séparément pour l'ensemble du réseau.

Cette séparation permet de distinguer les performances scientifiques globales des erreurs calculées sur un seul cas.

**Résultat :** les composants d'évaluation E4 que j'ai développés ont été intégrés à l'application commune dans le cadre de la Pull Request **#59**.

## 4. Tests automatisés

J'ai développé et exécuté des tests automatisés pour vérifier les composants de l'intégration E4.

Ces tests concernaient notamment :

- Les fichiers d'évaluation manquants ou invalides.
- Les valeurs numériques incorrectes.
- Les valeurs manquantes.
- La cohérence des budgets E3.
- Les populations de comparaison.
- Les filtres et les tableaux du dashboard.
- La navigation et la conservation de l'état dans Streamlit.

Les trois fichiers de tests concernés sont :

| Fichier | Tests réussis |
|---|---:|
| `test_e5_evaluation_service.py` | 54 |
| `test_e5_dashboard_comparison.py` | 39 |
| `test_e5_streamlit_navigation.py` | 17 |
| **Total** | **110** |

Ces tests ont permis de vérifier le comportement attendu des composants et de limiter les risques de régression lors de l'intégration.

## 5. Synchronisation et vérification de la version finale

J'ai récupéré les dernières modifications de la branche commune `dev` afin de tester l'application après les différentes intégrations.

Pour travailler sans modifier la branche commune, j'ai créé la branche personnelle `Team5-VF-Finale` à partir de la version récente de `dev`.

Cette organisation m'a permis de conserver mon travail précédent et d'effectuer les vérifications dans un environnement séparé.

J'ai ensuite lancé l'application Streamlit et parcouru les principales fonctionnalités proposées aux utilisateurs.

## 6. Validation fonctionnelle des modèles E2

J'ai testé les trois modèles disponibles pour les sites connus :

- HGB, modèle par défaut.
- MLP A, modèle entraîné.
- MLP B, variante expérimentale.

Les tests ont été réalisés sur le même compteur, « Totem 73 boulevard de Sébastopol, N-S », à la date du 31 août 2026.

| Modèle | Prévisions | Replis | MAE locale indicative |
|---|---:|---:|---:|
| HGB | 24/24 | 0 | 75,5 vélos/h |
| MLP A | 24/24 | 0 | 76,2 vélos/h |
| MLP B | 24/24 | 0 | 64,7 vélos/h |

J'ai vérifié le nombre d'heures prédites, les méthodes effectivement utilisées, les graphiques de prévision, les erreurs horaires et les tableaux de résultats.

Les trois modèles ont produit des prévisions complètes, sans repli, sur le cas sélectionné.

La MAE de MLP B était la plus faible sur cette journée. Cette observation constitue un contrôle local et non une conclusion sur les performances générales des modèles.

**Résultat :** les trois méthodes E2 ont fonctionné correctement sur le cas testé.

## 7. Validation fonctionnelle des modèles E3

J'ai également testé les méthodes de prévision destinées aux nouveaux sites :

- Chronos-2 gelé.
- Chronos-2 adapté v2.
- Comparaison des deux variantes.

Pour le cas étudié, les deux méthodes ont produit 24 prévisions sur 24, sans repli.

| Méthode | Prévisions | Replis | MAE locale indicative |
|---|---:|---:|---:|
| Chronos-2 gelé | 24/24 | 0 | 23,9 vélos/h |
| Chronos-2 adapté v2 | 24/24 | 0 | 19,9 vélos/h |

J'ai vérifié les courbes des deux méthodes, les observations, les erreurs horaires et les valeurs affichées.

La version adaptée a obtenu une erreur plus faible sur le cas sélectionné. Ce résultat reste local et ne remplace pas l'évaluation officielle E4.

**Résultat :** les parcours Chronos-2 gelé, adapté v2 et leur comparaison ont fonctionné correctement lors des tests.

## 8. Vérification des résultats officiels E4

J'ai vérifié directement dans l'interface les tableaux et les graphiques d'évaluation officielle.

Mes contrôles ont notamment porté sur :

- L'affichage des résultats des méthodes E2.
- L'affichage des résultats E3.
- La séparation des évaluations selon les périmètres.
- Les différentes métriques et populations de comparaison.
- La cohérence des valeurs affichées avec les résultats officiels consultés.
- La distinction entre MAE locale et MAE macro.

**Résultat :** les principales fonctionnalités de consultation de l'évaluation E4 se sont affichées correctement.

## 9. Vérification des visualisations et de l'interface

Pendant les tests de l'application, j'ai également vérifié :

- La sélection des compteurs et des méthodes.
- L'affichage de la carte interactive.
- Les indicateurs de prévision.
- Les courbes des valeurs prédites et mesurées.
- Les graphiques des erreurs horaires.
- Les tableaux détaillant les horizons de prévision.
- Les méthodes effectivement utilisées et les éventuels replis.
- La navigation entre les vues de prévision et d'évaluation.

Les contrôles réalisés n'ont pas révélé d'erreur bloquante sur les parcours testés.

J'ai communiqué à l'équipe un bilan des principales vérifications fonctionnelles.

## 10. Contribution au rapport collectif E5

J'ai contribué à la rédaction et à la consolidation du rapport collectif de l'Équipe 5.

Pour ce travail, j'ai consulté la documentation technique, les rapports des différentes équipes et les contributions documentées dans le dépôt.

J'ai notamment exploité :

- Les modules de `src/app/`.
- Les tests présents dans `tests/`.
- Les documents d'architecture.
- Les rapports expérimentaux et les rapports d'équipes.
- Les journaux des membres E5.
- Le rapport collectif initial préparé par Rachad.
- La documentation de la version finale de l'application.

À l'aide d'outils d'assistance à la rédaction, j'ai regroupé et organisé ces informations pour produire un rapport collectif consolidé.

Ce rapport présente l'architecture, les intégrations E1/E2/E3/E4, les visualisations, les tests, les difficultés techniques, les résultats et les contributions de l'équipe.

J'ai également travaillé sur une version Markdown plus synthétique et plus lisible, adaptée à une consultation sur GitHub et à un rendu universitaire.

Une attention particulière a été accordée à la distinction entre les fonctionnalités intégrées dans la branche commune et les travaux documentés sur d'autres branches.

## 11. Difficultés rencontrées et enseignements

### Gestion collaborative avec Git

La synchronisation des modifications a représenté une difficulté importante, en raison des contributions simultanées des différents membres.

J'ai appris à travailler avec des branches dédiées, à récupérer les mises à jour de `dev` et à protéger la version commune pendant mes vérifications.

### Fiabilité des résultats

L'intégration des évaluations E4 m'a permis de mieux comprendre l'importance des contrats de données, de la cohérence des résultats et de leur provenance.

J'ai notamment retenu qu'une valeur manquante ne doit jamais être interprétée comme un zéro.

### Interprétation scientifique

Les tests fonctionnels ont montré qu'une méthode peut obtenir une meilleure MAE sur une journée particulière sans être systématiquement meilleure sur l'ensemble des compteurs.

La distinction entre les contrôles locaux et l'évaluation officielle est donc essentielle.

### Documentation et travail collectif

La consolidation des contributions m'a permis d'acquérir une vision plus globale du fonctionnement de ParisPulse et de mieux comprendre les interactions entre les équipes E1, E2, E3, E4 et E5.

## 12. Bilan des réalisations

| Contribution | Travail réalisé |
|---|---|
| Validation des prévisions | Contrôles des formats et des fichiers CSV |
| Intégration E4 | Service de lecture et de validation des résultats officiels |
| Tableau de bord E4 | Métriques, comparaisons, couverture et provenance |
| Navigation Streamlit | Intégration de l'onglet E4 et des filtres |
| Tests automatisés E4 | 110 tests ciblés réussis |
| Gestion Git | Synchronisation avec `dev` et création de `Team5-VF-Finale` |
| Tests E2 | Vérification de HGB, MLP A et MLP B |
| Tests E3 | Vérification de Chronos-2 gelé, adapté v2 et comparaison |
| Visualisations | Contrôle des courbes, erreurs et tableaux |
| Évaluation officielle | Vérification des résultats affichés |
| Communication | Transmission du bilan des tests à l'équipe |
| Rapport collectif | Analyse documentaire, consolidation et rédaction Markdown |

## 13. Conclusion personnelle

Mon travail au sein de l'Équipe 5 a porté sur plusieurs aspects complémentaires du projet ParisPulse : le développement des validations, l'intégration des résultats scientifiques E4, les tests automatisés, la vérification de l'application finale et la documentation collective.

Les développements réalisés ont contribué à rendre les résultats officiels accessibles dans l'application et à renforcer leur présentation et leur vérification.

Les contrôles fonctionnels effectués ont permis de valider les principaux parcours E2, E3 et E4 sur les cas étudiés, sans erreur bloquante constatée.

Enfin, ma participation au rapport collectif m'a permis de synthétiser les contributions techniques de l'Équipe 5 et de mieux comprendre l'ensemble du système.

Cette expérience m'a apporté des compétences en Python, en validation de données, en visualisation, en intégration logicielle et en collaboration avec Git et GitHub.

---

## Références techniques

- `src/app/evaluation_service.py`
- `src/app/dashboard/comparison.py`
- `src/app/streamlit_app.py`
- `src/app/prediction_validation.py`
- `src/app/prediction_csv_validation.py`
- `tests/test_e5_evaluation_service.py`
- `tests/test_e5_dashboard_comparison.py`
- `tests/test_e5_streamlit_navigation.py`
- `tests/test_prediction_validation.py`
- `tests/test_prediction_csv_validation.py`
- Pull Request #59 — Intégration de l'évaluation officielle E4.
- Branche personnelle `Team5-VF-Finale`.
- Documentation `src/app/README.md`.
