# ParisPulse V2 — Guide de l'application (E5)

ParisPulse V2 est une application Streamlit qui permet d'explorer les compteurs vélo parisiens, de lancer une prévision sur les 24 prochaines heures et de consulter les résultats d'évaluation officiels E4. Elle réutilise les composants des équipes : données et inventaire E1, modèles E2 pour les sites connus, modèles E3 pour les nouveaux sites et cas/résultats d'évaluation E4.

## 1. Lancer l'application

Depuis la racine du dépôt :

```sh
./run.sh demo   # première utilisation : prépare les ressources et lance l'application
./run.sh app    # utilisations suivantes
```

Le premier lancement prépare l'instantané E1 et installe le groupe `dl` (dont PyTorch), nécessaire car l'application importe les dépendances de deep learning au démarrage.

Sous Windows, après avoir extrait `livraison/hist-20261117.zip` à la racine du dépôt :

```powershell
uv sync --locked --group dl
uv run --locked --group dl python -m streamlit run src/app/streamlit_app.py
```

L'application est accessible sur <http://localhost:8501>. Le premier calcul Chronos-2 télécharge les poids publics `amazon/chronos-2` depuis Hugging Face ; les calculs suivants peuvent réutiliser les ressources mises en cache. Le fond de carte OpenStreetMap nécessite Internet. La sélection par menu, les prévisions et les exports utilisent les fichiers locaux.

## 2. Prévision par compteur

L'application comporte deux onglets principaux : **Prévision par compteur** et **Évaluation officielle E4**. Le premier sert à explorer un compteur et à calculer un cas individuel ; le second présente les agrégations du protocole E4.

### Choisir un compteur

Dans la barre latérale, choisir le jeu de données puis le périmètre :

- **Tout le réseau** : affiche les sites connus, les nouveaux sites et les compteurs présents uniquement dans l'inventaire.
- **Sites connus** : limite la sélection aux compteurs relevant du rôle E2 (`S_train`).
- **Nouveaux sites** : limite la sélection aux compteurs relevant des rôles E3 (`S_dev_new` et `S_test_new`).

La carte distingue les sites connus (vert/turquoise), les nouveaux sites (bleu) et les compteurs sans méthode de prévision disponible (gris). Cliquer sur un point sélectionne le lieu ; le menu **Choix du compteur** permet de choisir précisément le compteur et son sens, notamment lorsque plusieurs sens partagent les mêmes coordonnées. Le menu donne également accès aux compteurs sans coordonnées.

Le statut affiché sous le compteur reprend l'information de sélection provenant de l'inventaire E1 : retenu, robustesse, réservé pour la validation, réservé pour le test ou exclu.

### Sites connus — E2

Après sélection d'un site connu, choisir une **Date de départ (minuit à Paris)** et une méthode. Le calendrier est propre au compteur : sa première date admissible dépend des premières mesures publiées et du délai de publication ; sa dernière date est le dernier jour comportant une mesure réelle pour ce compteur. Les dates hors de cette plage sont désactivées volontairement.

Les méthodes proposées sont :

- **HGB (modèle entraîné)**, modèle E2 proposé par défaut, utilisant le contexte E1 disponible au départ (calendrier, grèves et météo prévue) ;
- **Même heure la semaine précédente**, référence `y(t − 168 h)` ;
- **Médiane des quatre semaines précédentes**, médiane de `y(t − k × 168 h)`, pour `k = 1` à `4` ;
- **Comparer les deux références**, qui calcule les deux références pour le même cas et compare couverture, replis et durée.

Les cas E4 correspondant au compteur et à la date sont utilisés lorsqu'ils existent. Sinon, l'application construit un cas interactif `technique-e5`, sans modifier les fichiers d'évaluation E4.

### Nouveaux sites — E3

Pour un nouveau site, l'application affiche le **budget d'historique local** associé au cas E3 (24, 72 ou 168 heures). Dans le parcours par compteur, ce budget est déterminé par le cas/protocole disponible ; ce n'est pas le sélecteur de budget de l'évaluation officielle E4.

Par défaut, l'application propose les cas E3 disponibles dans `cases.csv` et, si l'option **Proposer les prévisions archivées** est activée, les cas présents dans les archives E3. L'option **Choisir une date libre** permet de créer un cas technique avec l'historique limité au budget local indiqué. Le calendrier d'une date libre est lui aussi borné par les mesures réellement disponibles et par la quantité d'historique nécessaire.

Selon les dépendances installées, les méthodes disponibles comprennent :

- **Chronos-2 gelé** : calcul à la demande, sans adaptation ;
- **Chronos-2 adapté v2** : calcul à la demande avec adaptation au profil local ;
- **Comparer Chronos-2 avant et après adaptation** : versions gelée et adaptée sur le même historique local ;
- **Référence locale E3** et **Comparer la référence locale et Chronos-2** ;
- les prévisions archivées E3 et leurs comparaisons, lorsque les fichiers correspondants existent.

Le calcul Chronos-2 à la demande nécessite le groupe `dl` (PyTorch et dépendances associées). Sans celui-ci, les méthodes nécessitant Chronos-2 ne sont pas proposées ; les méthodes locales et archives disponibles restent accessibles.

## 3. Lire une prévision

Cliquer sur **Calculer la prévision**. Pour une archive seule, le bouton devient **Ouvrir la prévision**. Le moteur appelé est déterminé par le rôle spatial du cas : E4 → E2 pour un site connu (`S_train`) et E4 → E3 pour un nouveau site (`S_dev_new` ou `S_test_new`).

Le résultat individuel présente :

- le nombre d'heures prédites sur 24 ;
- le nombre d'heures avec repli ;
- la MAE indicative du cas, lorsque les mesures cibles permettent de la calculer ;
- le temps de calcul disponible ;
- le graphique de prévision, les éventuelles mesures réelles et les statuts horaires ;
- le tableau des 24 horizons avec valeur, statut, méthode effectivement utilisée et raison d'un repli ou d'une indisponibilité.

La MAE de cette vue porte uniquement sur le cas sélectionné : elle ne doit pas être confondue avec la MAE macro officielle E4, calculée sur une population de cas.

### Replis et heures indisponibles

Si le HGB ne peut pas traiter un cas — par exemple une date antérieure à la fin de son apprentissage, le 1er juillet 2026 — l'application affiche un avertissement et utilise la référence hebdomadaire lorsque celle-ci peut fournir une valeur. Le tableau indique la méthode effective et la raison du repli.

Une référence peut également manquer d'une mesure historique pour certaines heures. Les heures qui ne peuvent être prédites ni par la méthode principale ni par le repli sont marquées **Indisponible**. Elles ne doivent pas être interprétées comme des prévisions égales à zéro. Si la prévision ne couvre pas les 24 heures, l'application affiche un avertissement de prévision incomplète.

### Onglets de l'étude

Après le calcul, quatre onglets donnent accès aux informations du cas :

| Onglet | Contenu |
| --- | --- |
| **Prévision** | Graphique, indicateurs, éventuelles erreurs horaires et tableau des 24 valeurs avec leur provenance. |
| **Historique disponible** | Mesures publiées avant l'origine du cas, utilisées comme historique d'entrée autorisé. |
| **Données manquantes** | Comptages observés, valeurs estimées par E1 et heures sans valeur. Pour un site connu, la fenêtre peut être réglée sur 7, 30 ou 90 jours ; pour un nouveau site, elle suit le budget d'historique local. |
| **Contexte E1** | Calendrier, grèves et bulletins météo connus à l'origine de la prévision. |

## 4. Évaluation officielle E4

L'onglet principal **Évaluation officielle E4** affiche les résultats agrégés fournis par E4. Il est distinct de la vue « Prévision par compteur » et ne dépend pas du compteur actuellement sélectionné. Le périmètre choisi dans la barre latérale détermine les sous-vues affichées : **Sites connus** affiche E2, **Nouveaux sites** affiche E3 et **Tout le réseau** affiche les deux équipes dans des sous-onglets séparés.

Pour E2, la page présente les méthodes de sites connus. Pour E3, elle propose en plus le sélecteur de **Budget d'historique local** : 24 h, 72 h ou 168 h. Pour chaque équipe et budget E3 disponible, l'utilisateur peut choisir la population de comparaison :

- **self** : chaque méthode est évaluée sur ses propres cas ; les effectifs peuvent différer, donc le classement est indicatif lorsque les populations ne sont pas identiques ;
- **common_complete** : méthodes comparées sur les mêmes cas complets, ce qui permet une comparaison plus directe.

La page affiche les métriques officielles disponibles (MAE macro, RMSE, R², biais), les effectifs de cas/heures comparés, les compteurs évaluables, la couverture 24 h et les cas avec repli. Un tableau de couverture E4, les identifiants de la population et la provenance de l'évaluation sont également consultables. La provenance reprend notamment l'équipe, l'expérience, le protocole, l'instantané, la date de génération, le script et les sorties déclarées dans le manifeste.

Les résultats E2 et E3 restent présentés séparément ; leurs scores ne sont pas mélangés dans un même classement. Les données officielles proviennent du protocole E4 `proto-v1` pour l'instantané sélectionné. Si les fichiers d'une équipe sont manquants ou invalides, l'application signale le problème pour cette équipe sans confondre ses résultats avec ceux de l'autre.

## 5. Adaptation v2 de Chronos-2

Chronos-2 n'est **pas réentraîné**. Pour chaque heure cible, la prévision est mélangée avec la médiane des mesures locales à la même heure (heure de Paris), calculée sur le seul historique local autorisé :

```text
prévision = max(0, poids × Chronos-2 + (1 − poids) × profil local)
```

Si le profil local manque pour une heure, la prévision Chronos-2 est conservée. Les poids choisis par E3 sur une grille de validation sont **0,80** (budget 24 h), **0,80** (72 h) et **0,85** (168 h). Ils sont enregistrés dans [artifacts/models/e3-chronos2-adapted-v2/](../../artifacts/models/e3-chronos2-adapted-v2/). Les mêmes cas de validation contribuent au choix et à l'évaluation de l'adaptation ; un gain mesuré sur ces sites peut donc être optimiste et doit être confirmé sur des données de test indépendantes. Voir la [fiche E3](../../reports/experiments/E3-chronos-adapted-v2.md).

## 6. Exports

- **Télécharger cases.csv** exporte une ligne décrivant le cas sélectionné : compteur, date d'origine, scénario, rôle spatial, protocole et, pour E3, budget et bornes de l'historique local.
- **Télécharger l'étude (.zip)** exporte le cas, les prévisions, le manifeste de provenance et les coûts disponibles. Selon les résultats et la comparaison disponible, l'archive peut aussi contenir `case_runs.csv`, `observations.csv` et `errors.csv`.

Le manifeste précise notamment la source, la méthode, le délai de publication, le nombre d'heures prévues, les statuts et, lorsque les mesures ont été révélées, la portée et la MAE du contrôle local.

## 7. Intégration des équipes

```mermaid
flowchart LR
    E1[(E1 : données et inventaire)] -->|compteurs, comptages, contexte| APP[Application E5]
    E4[(E4 : cas, protocole et scores)] -->|rôle spatial, cas, scores officiels| APP
    APP -->|site connu : S_train| E2[E2 : modèles sites connus]
    APP -->|nouveau site : S_dev_new / S_test_new| E3[E3 : modèles nouveaux sites]
    E2 --> APP
    E3 --> APP
    APP -->|interface, graphiques, statuts et exports| USER[Utilisateur]
```

- **E1** fournit l'inventaire, les comptages et le contexte. L'historique transmis au moteur est limité aux mesures publiées avant l'origine du cas (délai de publication de 24 h par défaut).
- **E4** fournit les cas et rôles spatiaux qui orientent le routage E2/E3, ainsi que les scores, la couverture et les manifestes utilisés dans l'onglet d'évaluation officielle.
- **E2** calcule les prévisions pour les sites connus ; le HGB peut se replier sur une référence lorsque le cas est hors de son domaine de support.
- **E3** fournit les modèles et références pour les nouveaux sites, sur le budget d'historique local associé au cas.
- **E5** orchestre le parcours Streamlit, rend les graphiques et statuts compréhensibles et permet l'export des études.

## 8. Limites et points de vigilance

- La MAE de l'onglet **Prévision par compteur** est un contrôle local sur un seul cas. Pour comparer les méthodes sur une population de validation, utiliser l'onglet **Évaluation officielle E4**.
- Le MLP d'E2 n'est pas proposé dans le menu de prévision interactive par compteur ; ses résultats peuvent toutefois apparaître dans l'évaluation officielle E2 si les scores E4 correspondants sont fournis. TimesFM et certaines variantes MLP E3 sont accessibles via les archives lorsqu'elles sont présentes.
- Le calendrier des sites connus est volontairement limité à la plage de dates comportant des mesures réelles pour le compteur sélectionné. Exemple observé pendant la validation : pour **39 quai François Mauriac – NO-SE** (`100036718-104036718`), la dernière date avec mesure est le **5 juillet 2026** ; le 31 août est donc désactivé dans l'interface. Ce comportement du calendrier est normal côté E5.
- Un signalement séparé concerne le comportement du HGB pour ce même compteur : une prévision au 31 août 2026 aurait été observée alors que le compteur ne mesurait plus depuis le 5 juillet, sans avertissement. Ce cas n'a pas pu être reproduit via l'interface, puisque la date est désactivée. E2 doit confirmer si ce comportement du modèle est attendu ; E1 doit confirmer le statut du compteur. Aucune correction de code E5 n'a été décidée à ce stade.
- Les dates associées aux rôles `S_test_new` peuvent relever du test final réservé ; respecter les statuts et les consignes du protocole E4.
- Le fond de carte OpenStreetMap nécessite Internet. Le téléchargement initial des poids Chronos-2 nécessite également un accès réseau si les poids ne sont pas déjà en cache.
- Certains modules du dossier `src/app/dashboard/` ne sont pas utilisés par le parcours Streamlit courant ; les vues effectivement utilisées incluent notamment `comparison.py`, `coverage.py` et `forecast_case.py`.

## 9. Validation E5 de l'application

La validation de l'application a été réalisée sur le commit
`2254614f34c86029363c2af95308c1b8a306ce84`.

Résultats des contrôles :

- Tests automatisés : 570 tests passés et 2 sous-tests passés.
- Ruff lint : aucune erreur.
- `uv lock --check` : verrouillage cohérent.
- Ruff format : 11 fichiers signalés à reformater, 91 déjà formatés.

Les tests manuels ont couvert les sites connus et nouveaux, les prévisions
HGB et Chronos-2, les replis, les données incomplètes, les comparaisons
officielles E2/E3, les exports et le redémarrage de l'application.

Aucun reformatage global n'a été appliqué afin de ne pas modifier sans
coordination les fichiers appartenant aux autres contributions.