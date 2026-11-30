# Journal individuel - ParisPulse

**Étudiante :** Sandra Oubakouk  
**Équipe :** E5 -- Application et intégration  
**Période :** du 10 au 30 novembre 2026  
**Outils :** Python, Streamlit, pandas, NumPy, Plotly, Folium, Git, GitHub, pytest, Ruff et uv.

## 1. Du 10 au 23 novembre -- Organisation et coordination du projet

### Objectif personnel

Organiser le développement de l'application alors que les données, les modèles et les résultats d'évaluation sont produits simultanément par quatre autres équipes.

### Travail réalisé

- Participation à la définition de l'architecture collaborative du projet.
- Organisation du dépôt GitHub et des branches de développement.
- Mise en place d'une démarche d'intégration progressive des contributions.
- Identification des dépendances entre l'application et les équipes E1, E2, E3 et E4.
- Participation à la répartition des missions au sein de l'équipe E5.
- Échanges avec les équipes partenaires concernant les ressources nécessaires au fonctionnement de l'application.
- Participation à la définition des formats d'échange et des informations nécessaires à l'exécution des prévisions.

### Difficultés rencontrées

La principale difficulté au début du projet était que notre équipe dépendait directement de l'avancement des quatre autres équipes.

Nous ne disposions pas immédiatement de toutes les données définitives, des modèles entraînés ni des résultats d'évaluation. Les interfaces de communication entre les différentes parties du projet étaient également susceptibles d'évoluer.

Il fallait donc développer l'application sans attendre que l'ensemble des composants soit terminé.

### Solutions et décisions

J'ai participé à la mise en place d'une organisation reposant sur :

- Une branche commune `dev`.
- Des branches dédiées aux différentes contributions.
- Des Pull Requests pour intégrer les modifications.
- Une intégration progressive des fonctionnalités.
- Des vérifications avant chaque fusion importante.

Cette organisation permettait de travailler indépendamment tout en limitant le risque d'écraser les contributions des autres membres.

Nous avons retenu Streamlit pour développer l'application, notamment pour faciliter l'intégration directe des fonctions Python fournies par les autres équipes.

---

## 2. 24 novembre -- Intégration de la carte et unification de l'application

### Objectif personnel

Permettre à l'utilisateur d'explorer les compteurs vélo parisiens, de sélectionner un compteur et d'accéder aux prévisions correspondantes.

### Travail réalisé

- Développement et intégration de la carte interactive des compteurs.
- Utilisation de Folium et Streamlit pour la navigation géographique.
- Exploitation des identifiants, coordonnées et sens de circulation fournis par E1.
- Intégration de la sélection des compteurs dans le parcours de prévision.
- Participation à l'unification des différents composants de l'application.
- Participation à la définition du routage vers les moteurs de prévision.

### Difficultés rencontrées

Plusieurs compteurs peuvent partager les mêmes coordonnées géographiques tout en correspondant à des directions de circulation différentes.

Une sélection fondée uniquement sur la position géographique risque donc de créer une ambiguïté sur le compteur réellement étudié.

Il fallait également intégrer la carte à une application dont les autres composants étaient encore en cours de développement, sans perdre les fonctionnalités déjà disponibles.

### Solutions apportées

J'ai participé à l'intégration d'un parcours combinant une carte interactive et un menu de sélection permettant d'identifier précisément les compteurs et leurs directions.

L'identifiant du compteur constitue une information essentielle pour transmettre le bon cas aux services de prévision.

La carte facilite l'exploration du réseau, tandis que le menu garantit une sélection plus précise.


### Retour du professeur et adaptation

Lors du point d'avancement, le professeur nous a notamment demandé :

- Une meilleure représentation des données manquantes.
- Une indication explicite des situations où la prévision échoue.
- Une intégration des visualisations dans le parcours principal.

Ces remarques ont orienté la suite de mon travail vers l'amélioration des diagnostics et des graphiques.

### Preuves

- [PR nº 15 -- Routage et visualisations](https://github.com/SandraOub20/ParisPulse/pull/15)
- [PR nº 16 -- Prévisions CSV](https://github.com/SandraOub20/ParisPulse/pull/16)

---

## 3. 27 novembre -- Intégration des nouveaux sites E3 et des budgets fixes

### Objectif personnel

Intégrer les méthodes de prévision E3 pour les nouveaux sites tout en respectant les restrictions concernant la quantité d'historique local disponible.

### Travail réalisé

À la suite des échanges avec E3, on a intégré un mécanisme d'attribution fixe des budgets d'historique local aux nouveaux compteurs.

Les trois budgets disponibles sont :

- 24 heures.
- 72 heures.
- 168 heures.

Chaque couple compteur/site doit conserver le même budget dans l'application, indépendamment de la date ou de la méthode sélectionnée.

J'ai développé le script `src/app/generate_app_cases.py`, chargé de produire un catalogue spécifique à l'application à partir des cas officiels E4.

### Difficultés rencontrées

Les fichiers officiels d'évaluation contiennent plusieurs cas pour un même compteur, correspondant à différents budgets d'historique.

Il n'était donc pas suffisant de reprendre directement ces fichiers dans l'application : cela aurait permis de modifier le budget d'un compteur selon le cas sélectionné, contrairement au fonctionnement demandé par E3.

Il fallait également garantir la cohérence du budget dans plusieurs parcours.

### Solution développée

J'ai choisi de créer un catalogue dédié à l'application, sans modifier les cas officiels d'évaluation.

Le script :

1. Charge les cas officiels E4.
2. Sélectionne les cas concernant les nouveaux sites.
3. Identifie les couples compteur/site.
4. Attribue les budgets de manière déterministe.
5. Conserve les cas correspondant au budget attribué.
6. Vérifie que chaque couple possède un seul budget.
7. Génère `src/app/cases-app.csv`.

J'ai ensuite adapté le service et l'interface pour utiliser cette attribution fixe dans les différents parcours.


### Décision et transmission

J'ai conservé les deux versions de Chronos-2 dans l'application afin de permettre leur comparaison.

Le catalogue dédié permet de respecter le fonctionnement demandé par E3 sans modifier les fichiers scientifiques d'E4.

Les changements ont été fusionnés dans `dev` et sont utilisés dans l'application commune.

### Preuves

- [PR nº 52 -- Intégration E3 et budgets fixes](https://github.com/SandraOub20/ParisPulse/pull/52)
- [Script de génération des cas](../../src/app/generate_app_cases.py)
- [Catalogue des cas E3](../../src/app/cases-app.csv)
- [Service de prévision](../../src/app/service.py)
- [Application Streamlit](../../src/app/streamlit_app.py)

---

## 4. 27-28 novembre -- Visualisation des erreurs et diagnostic des prévisions

### Objectif personnel

Répondre aux remarques du professeur en améliorant la représentation des données manquantes, des échecs de prévision et des méthodes de secours.

### Travail réalisé

J'ai amélioré les graphiques afin de distinguer clairement trois situations :

- Une prévision valide produite par la méthode principale.
- Une prévision obtenue par une méthode de repli.
- Une heure pour laquelle aucune prévision valide n'est disponible.

J'ai également développé une visualisation des erreurs horaires permettant de comparer les prévisions aux observations réelles.

### Difficultés rencontrées

Une prévision peut être partiellement disponible : le modèle peut réussir pour certaines heures et échouer pour d'autres.

Il fallait donc éviter plusieurs erreurs d'interprétation :

- Représenter une prévision indisponible comme une valeur nulle.
- Présenter une prévision de secours comme une réussite du modèle principal.
- Calculer une erreur pour une heure sans observation réelle.
- Afficher uniquement une MAE sans montrer la couverture correspondante.


### Solutions développées

J'ai intégré des représentations spécifiques :

- Des courbes distinctes pour les différentes méthodes.
- Des losanges orange pour les prévisions obtenues par repli.
- Des croix rouges pour les heures indisponibles.
- Des infobulles indiquant le statut, la méthode utilisée et les raisons de refus lorsqu'elles sont disponibles.

Pour les heures indisponibles, j'ai utilisé une représentation séparée afin de ne pas leur attribuer artificiellement une valeur de trafic.

Le graphique utilise les résultats du service d'évaluation locale. Il ne recalcule pas les métriques officielles E4.


### Décision et transmission

J'ai choisi d'afficher les erreurs horaires automatiquement après le calcul afin de rendre le diagnostic directement accessible à l'utilisateur.

### Preuves

- [PR nº 58 -- Diagnostics et erreurs horaires](https://github.com/SandraOub20/ParisPulse/pull/58)
- [Graphiques de prévision](../../src/app/dashboard/forecast_case.py)
- [Graphiques des erreurs horaires](../../src/app/dashboard/case_errors.py)

---

## 5. 28 novembre -- Intégration de l'évaluation officielle E4

### Objectif personnel

Intégrer le travail de Giovanni concernant l'évaluation officielle E4 sans perdre les fonctionnalités déjà fusionnées dans la branche commune.

### Travail réalisé

Giovanni a développé le service de lecture des résultats officiels E4 et le tableau de bord de comparaison des méthodes.

Ma contribution a consisté à récupérer, intégrer et tester son travail dans la version récente de `dev`.

### Difficultés rencontrées

La branche contenant les modifications E4 avait évolué séparément de la branche commune.

Entre-temps, les budgets fixes E3, les nouvelles visualisations et plusieurs corrections avaient déjà été intégrés dans `dev`.

Une fusion globale d'une ancienne branche risquait donc d'introduire des conflits ou de récupérer des modifications devenues obsolètes.

Il était également nécessaire de vérifier que la nouvelle interface d'évaluation ne perturbait pas le parcours de prévision individuelle.

### Solution technique

J'ai créé une branche d'intégration à partir de la version récente de `dev`.

J'ai utilisé la commande Git `cherry-pick` pour récupérer précisément les trois commits nécessaires :

- `c1cc9da`
- `8a14d8b`
- `a915f1e`

Cette méthode m'a permis de récupérer les contributions utiles sans fusionner l'ensemble de l'ancienne branche.

L'intégration de ces commits s'est effectuée sans conflit.

J'ai ensuite vérifié les fichiers modifiés et la conservation des fonctionnalités précédemment intégrées.

### Tests et correction des problèmes

Une première campagne a donné 135 tests réussis.

Lors des vérifications de qualité du code, Ruff a signalé des problèmes d'organisation des imports.

J'ai corrigé ces problèmes et appliqué le formatage uniquement aux fichiers concernés par notre équipe.

Je n'ai pas effectué de correction globale des fichiers des autres équipes afin d'éviter des modifications non coordonnées.

Après ces corrections, une nouvelle campagne a donné :

- 169 tests réussis.
- 2 sous-tests réussis.

J'ai également vérifié manuellement :

- Le périmètre Sites connus.
- Le périmètre Nouveaux sites.
- Le périmètre Tout le réseau.
- Les filtres de budgets E3.
- Les populations de comparaison.
- La conservation du parcours de prévision par compteur.


### Résultat et transmission

L'évaluation officielle E4 est désormais accessible dans un onglet indépendant du parcours individuel.

Le travail initial de Giovanni a été intégré, testé et fusionné dans `dev`.

Cette étape m'a permis de mettre en pratique l'intégration ciblée de contributions Git et les tests de non-régression dans un projet collaboratif.

### Preuves

- [PR nº 59 -- Intégration E4](https://github.com/SandraOub20/ParisPulse/pull/59)
- [Service d'évaluation](../../src/app/evaluation_service.py)
- [Tableau de bord E4](../../src/app/dashboard/comparison.py)

---

## 6. 28 novembre -- Intégration des deux modèles MLP d'E2

### Objectif personnel

Intégrer les deux modèles neuronaux fournis par E2 tout en conservant le HGB comme méthode proposée par défaut.

### Travail réalisé

À la demande d'E2, j'ai intégré les deux variantes MLP déjà entraînées et disponibles dans le dépôt :

| Modèle | Identifiant |
| --- | --- |
| MLP A | `e2-mlp-ctx-20260701-s0-9ce9` |
| MLP B | `e2-mlp-ctx-20260701-s0-37f5` |

J'ai adapté :

- Le routage dans le service de prévision.
- La sélection des méthodes dans l'interface.
- Les identifiants des modèles transmis au moteur E2.
- Les libellés des méthodes.
- Les avertissements concernant les refus de prévision.
- Les raisons affichées dans les graphiques.

Je n'ai pas réentraîné les modèles ni modifié leurs poids.

### Difficultés rencontrées

Les deux variantes MLP utilisent la même famille de modèles, mais correspondent à des ressources entraînées différentes.

Il fallait donc garantir que la sélection effectuée par l'utilisateur conduise au chargement du bon modèle.


### Solution développée

J'ai associé explicitement chaque méthode à son identifiant de modèle.

Le service appelle ensuite l'interface de prévision fournie par E2 avec l'identifiant correspondant.

J'ai conservé le HGB comme méthode proposée par défaut et distingué clairement MLP B comme variante expérimentale.


### Tests de non-régression

- 29 tests automatiques réussis.
- Vérifications Ruff réussies.
- Contrôle de la conservation du résultat HGB.
- Vérification du fonctionnement du parcours E3 avec un budget fixe de 72 heures.
- Vérification de l'évaluation officielle E4.
- Vérification des avertissements et des graphiques de repli.


### Transmission

Les deux modèles MLP sont désormais accessibles dans l'application commune.

Cette intégration permet d'exploiter les modèles fournis par E2 sans avoir à passer par leurs scripts d'exécution en ligne de commande.

### Preuves

- [PR nº 60 -- Intégration MLP A et MLP B](https://github.com/SandraOub20/ParisPulse/pull/60)
- [Service de prévision](../../src/app/service.py)
- [Application Streamlit](../../src/app/streamlit_app.py)
- [Graphiques de prévision](../../src/app/dashboard/forecast_case.py)

---

## 7. 28 novembre -- Finalisation visuelle et stabilisation de l'application

### Objectif personnel

Améliorer la lisibilité et l'ergonomie de l'application sans modifier son comportement scientifique ni introduire de régression.

### Travail réalisé

- Refonte de la bannière de présentation.
- Ajout d'une illustration locale.
- Création de cartes dynamiques dans la barre latérale.
- Personnalisation du panneau de configuration.
- Harmonisation des couleurs et des libellés.
- Amélioration de la lisibilité des graphiques de comparaison E4.
- Actualisation des libellés attendus dans les tests de navigation.

### Difficultés rencontrées

Les modifications de présentation peuvent sembler indépendantes du fonctionnement technique, mais elles peuvent également perturber certains tests de navigation ou modifier des éléments nécessaires à l'identification des composants de l'interface.


### Solution et contrôles

J'ai créé une branche dédiée à la finalisation visuelle.

Les changements ont été limités à l'interface, aux graphiques concernés, à l'illustration et aux tests de navigation.

Je n'ai pas modifié les données, les modèles ou le calcul des scores.

Les contrôles Ruff et les 56 tests ciblés de navigation et de comparaison ont réussi.

Les modifications ont ensuite été fusionnées dans `dev`.


### Preuves

- [PR nº 61 -- Finalisation du design](https://github.com/SandraOub20/ParisPulse/pull/61)
- Version intégrée dans `dev` : `4c5dbde`.

---

## 8. 28-30 novembre -- Vérification des contributions et préparation du rendu

### Objectif personnel

Vérifier la cohérence de la version commune, identifier les contributions restantes et limiter les risques de régression avant la remise du projet.

### Travail réalisé

Après les principales intégrations, j'ai effectué une vérification des branches et des contributions restantes.


### Coordination de la fin du projet

J'ai participé à l'identification des tâches restantes :

- Documentation de l'application.
- Actualisation du rapport collectif.
- Documentation des tests.
- Vérification des procédures d'installation.
- Préparation des démonstrations.
- Finalisation des journaux individuels.

Cette étape m'a permis de mieux comprendre que la réussite d'un projet collaboratif ne dépend pas seulement du développement de nouvelles fonctionnalités, mais également de la capacité à sélectionner, intégrer et stabiliser les contributions.

---

## 9. 30 novembre -- Actualisation de la documentation finale

### Objectif personnel

Garantir que la documentation remise corresponde au fonctionnement réel de l'application et facilite sa prise en main.

---

## 10. Synthèse de mes contributions

| Domaine | Contribution personnelle |
| --- | --- |
| Organisation | Coordination technique, branches Git et intégration progressive |
| Interface | Carte, sélection des compteurs et unification du parcours |
| E3 | Budgets fixes, catalogue dédié, adaptation du routage et contrôles |
| Visualisations | Prévisions, replis, indisponibilités et erreurs horaires |
| E4 | Intégration ciblée du travail de Giovanni et tests de non-régression |
| E2 | Intégration des modèles MLP A et MLP B |
| Ergonomie | Harmonisation finale de l'interface et des graphiques |
| Qualité | Tests automatisés, corrections Ruff et vérifications manuelles |
| Stabilisation | Analyse des risques liés aux anciennes branches |


### Principales intégrations

| Pull request | Contribution |
| --- | --- |
| [PR nº 15](https://github.com/SandraOub20/ParisPulse/pull/15) | Routage et visualisations |
| [PR nº 16](https://github.com/SandraOub20/ParisPulse/pull/16) | Prévisions CSV |
| [PR nº 52](https://github.com/SandraOub20/ParisPulse/pull/52) | Intégration E3 et budgets fixes |
| [PR nº 58](https://github.com/SandraOub20/ParisPulse/pull/58) | Diagnostics et erreurs horaires |
| [PR nº 59](https://github.com/SandraOub20/ParisPulse/pull/59) | Intégration E4 |
| [PR nº 60](https://github.com/SandraOub20/ParisPulse/pull/60) | Intégration MLP |
| [PR nº 61](https://github.com/SandraOub20/ParisPulse/pull/61) | Finalisation visuelle |

---

## 11. Bilan personnel

Ce projet m'a permis de mettre en pratique mes compétences en développement Python, en intégration de modèles de machine learning et de deep learning, en visualisation de données et en développement collaboratif.

Mon travail a principalement consisté à transformer les contributions produites indépendamment par les différentes équipes en une application commune cohérente et utilisable.

La principale difficulté n'était pas uniquement de développer les fonctionnalités, mais de garantir leur compatibilité dans un environnement qui évoluait constamment.


Cette situation m'a amenée à adopter progressivement une démarche fondée sur :

- Des branches dédiées.
- Des intégrations ciblées.
- La vérification des fichiers modifiés.
- Des tests automatisés avant fusion.
- Des contrôles manuels sur des cas réels.
- Des tests de non-régression après chaque intégration importante.
- Une attention particulière à la documentation.

Sur le plan scientifique, ce projet m'a également permis de mieux comprendre les limites des métriques de prévision.

Enfin, ce projet m'a permis de renforcer mes compétences en coordination technique et en intégration logicielle, notamment à travers les échanges avec les autres équipes et la stabilisation progressive de l'application.

## 12. Limites et perspectives

Les essais manuels réalisés dans le cadre de mes contributions constituent principalement des contrôles d'intégration. Ils ne remplacent pas les évaluations scientifiques globales effectuées par E4.

Les résultats des campagnes de tests sont associés aux versions sur lesquelles ils ont été obtenus.

Des améliorations complémentaires pourraient être envisagées concernant la fraîcheur des données, la gestion des compteurs inactifs et la traçabilité des exports, à condition de respecter les responsabilités des différentes équipes et de valider leur compatibilité avec l'application.

À l'approche du rendu, on a  néanmoins privilégié la stabilité, la reproductibilité et la transparence des fonctionnalités existantes plutôt que l'ajout de développements supplémentaires.