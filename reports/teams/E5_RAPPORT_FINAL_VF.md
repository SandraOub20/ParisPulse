# ParisPulse : prévision de la fréquentation cyclable à Paris

> **Voir le PDF** (`E5_RAPPORT_FINAL_3.pdf`) pour la version complète avec les figures.

**Rapport collectif de l’Équipe 5 — Application et intégration**

M2 Informatique, Informatique pour la science des données — Université Paris-Saclay, 2026–2027

Sandra Oubakouk, Lynn Khalil, Rachad Souaiby, Giovanni Dasilva, Elie Chahoud — 30 novembre 2026

---

## 1. Introduction, problématique et démarche

ParisPulse vise à prévoir les 24 prochaines heures de fréquentation d’un compteur vélo parisien, puis à comparer cette prévision aux mesures réelles. Le projet distingue les sites connus, dotés d’un historique long (E2), et les nouveaux sites, qui ne disposent que de 24 h, 72 h ou 168 h d’historique local (E3).

| Équipe | Responsabilité | Dossier principal |
|---|---|---|
| E1 | Données, qualité, contexte | `src/data/` |
| E2 | Prévision sur sites connus | `src/models/known/` |
| E3 | Prévision sur nouveaux sites | `src/models/new/` |
| E4 | Protocole, cas et évaluation | `src/eval/` |
| **E5** | **Application, intégration, visualisation, export** | **`src/app/`** |

> **Problématique.** Comment intégrer des données, des modèles prédictifs et des résultats d’évaluation développés indépendamment par plusieurs équipes dans une application unique, interactive, fiable et reproductible, tout en respectant les contraintes scientifiques du protocole ?

**Démarche.** Nous avons privilégié la modularité (interface, services et visualisations séparés), la coordination entre équipes (une branche et une Pull Request par intégration), la validation de chaque échange et des contrôles sur des cas réels, y compris des cas de refus, de repli et de prévision partielle.

Ces principes se traduisent par quatre contraintes de conception :

1. ne pas recopier les calculs : l’application appelle les fonctions d’E2 et d’E3, et les contrats communs (`src/models/schemas.py`, `src/eval/cases.py`) sont importés ;
2. ne transmettre aux modèles que l’information disponible à l’origine de la prévision ;
3. calculer la prévision sans les mesures cibles, qui ne sont lues qu’ensuite ;
4. distinguer sites connus et nouveaux sites, et rendre visibles les replis et les échecs.

La qualité de l’application ne se mesure donc pas à une performance prédictive propre, mais à la fidélité de l’intégration.

## 2. Notre rôle

Notre mission principale consiste à réunir les contributions des quatre autres équipes dans une application commune, interactive, fiable et reproductible.

| Responsabilité | Réalisation |
|---|---|
| Coordination entre les équipes | Définition des formats d’échange et intégration progressive des contributions |
| Développement de l’interface | Création et harmonisation de l’application Streamlit |
| Exploration du réseau | Carte interactive, sélection des compteurs et filtrage des périmètres |
| Routage des prévisions | Orientation automatique des cas vers le moteur E2 ou E3 |
| Intégration des modèles E2 | HGB, MLP A, MLP B et méthodes de référence |
| Intégration des modèles E3 | Chronos-2 gelé et adapté, références locales et prévisions archivées |
| Gestion des budgets E3 | Attribution des budgets fixes et génération d’un catalogue de 760 cas |
| Respect du protocole | Contrôle de l’historique autorisé et validation des prévisions |
| Gestion des échecs | Identification des refus, des replis et des heures indisponibles |
| Visualisation des résultats | Courbes de prévision, observations et erreurs horaires |
| Analyse des données manquantes | Distinction entre mesures réelles, données imputées et données indisponibles |
| Intégration de l’évaluation E4 | Tableau de bord officiel, filtres et comparaison des performances |
| Optimisation des performances | Lecture des données par blocs et mise en cache |
| Export et traçabilité | Téléchargement des cas, prévisions, erreurs et métadonnées |
| Tests et fiabilisation | Tests automatisés, expérimentations réelles et contrôles de non-régression |
| Documentation et reproductibilité | Guides d’utilisation, procédures d’installation et validation sur un clone neuf |

**Frontière de responsabilité.** Nous ne développons ni n’entraînons les modèles d’E2 et d’E3, nous ne recalculons aucune métrique officielle et nous ne modifions pas les cas E4.

**Organisation.** Chaque contribution est développée sur une branche dédiée, puis fusionnée dans la branche commune `dev` par Pull Request après vérification. Notre travail s’est déroulé en six phases.

| Phase | Travaux réalisés | Résultats obtenus |
|---|---|---|
| Cadrage et organisation | Définition des responsabilités, architecture collaborative et coordination avec les équipes partenaires | Environnement de travail commun et conventions d’intégration |
| Développement du socle applicatif | Création de l’interface Streamlit, carte interactive, sélection des compteurs et premiers mécanismes de prévision | Première application fonctionnelle |
| Intégration des modèles | Routage E2/E3, intégration du HGB, des MLP et de Chronos-2, attribution des budgets fixes | Deux parcours de prévision opérationnels |
| Enrichissement fonctionnel | Intégration des évaluations E4, graphiques, données manquantes, diagnostics et exports | Application unifiée et résultats interprétables |
| Expérimentation et fiabilisation | Tests automatisés, contrôles sur des cas réels et gestion des replis | Validation des fonctionnalités et identification des limites |
| Finalisation et livraison | Harmonisation visuelle, documentation, vérification de l’installation et préparation des démonstrations | Application documentée et préparée pour la restitution |

> **Remarque.** Lorsqu’une branche de travail était trop éloignée de `dev`, nous ne l’avons pas fusionnée directement : nous avons appliqué uniquement les commits utiles par *cherry-pick* sur une base récente, afin de ne pas réintroduire des versions dépassées des fichiers des autres équipes.

## 3. Architecture de l’application

### 3.1 Vue fonctionnelle

L’interface décide de ce qui est affiché, les services décident de ce qui est calculé et vérifient ce qui est produit, et les visualisations ne réalisent aucun calcul scientifique.

### 3.2 Routage intelligent des cas vers les moteurs de prévision

Notre principale difficulté était d’intégrer plusieurs moteurs de prévision développés indépendamment, chacun avec ses propres contraintes et ses propres méthodes. Pour éviter que l’interface ne dépende directement de chaque modèle, nous avons mis en place une couche de routage centralisée dans `service.py`. Elle sélectionne le moteur approprié selon le rôle spatial du compteur et le scénario du cas.

Le routage s’effectue à deux niveaux. Nous identifions d’abord l’équipe responsable : E2 pour un site connu, E3 pour un nouveau site ; une combinaison incohérente est refusée. Nous exécutons ensuite la méthode choisie par l’utilisateur. Pour les sites connus, le calcul est dirigé vers le HGB, les MLP A et B ou les méthodes de référence. Pour les nouveaux sites, il est dirigé vers Chronos-2 gelé, Chronos-2 adapté, la référence locale ou les prévisions archivées compatibles, toujours dans le respect du budget fixe du compteur. Le routage ne sélectionne donc pas automatiquement le meilleur modèle selon ses performances : le moteur dépend du cas, et la méthode dépend du choix de l’utilisateur.

Nous ne masquons aucun échec. Lorsqu’un modèle refuse un cas, la méthode de repli prévue par l’équipe concernée est utilisée et clairement signalée, avec la raison du refus ; les heures sans résultat restent indisponibles et ne sont jamais remplacées par zéro. Avant toute transmission à l’interface, nous vérifions enfin que les résultats sont conformes au contrat commun de prévision.

Cette architecture présente plusieurs avantages : elle est modulaire, facilite l’intégration de nouveaux modèles, centralise les contrôles, réduit les risques d’incompatibilité entre équipes et garantit le respect du protocole scientifique.

### 3.3 Causalité, validation et performances

- **Respect de la causalité :** nous utilisons uniquement les données disponibles au moment de la prévision, en respectant le délai de publication de 24 heures et le budget d’historique des nouveaux sites.
- **Validation des prévisions :** nous vérifions que les résultats couvrent bien les 24 horizons attendus, que les valeurs sont cohérentes et que les échecs sont correctement signalés.
- **Optimisation des performances :** nous utilisons un système de cache pour éviter de recharger inutilement les données. Celui-ci est actualisé lorsque les fichiers sources changent.
- **Séparation des scores :** l’erreur calculée sur un cas reste indicative et distincte des scores officiels E4, présentés dans un onglet dédié.

## 4. Intégration des données E1

L’application lit l’instantané `hist-20261117` : inventaire des compteurs, qualité, comptages (environ 414 Mo) et contexte. L’inventaire produit une ligne par compteur directionnel, sans additionner les sens d’un même site. En cas de conflit sur le statut E1, nous avons choisi de rendre le compteur inutilisable plutôt que de lui attribuer un rôle supposé.

*Tableau 1 : Inventaire de l’instantané : 113 compteurs directionnels, répartis sur 58 sites.*

| Rôle déduit | Compteurs | Statuts E1 |
|---|---:|---|
| `S_train` (E2) | 97 | 67 `retained` et 30 `robustness` |
| `S_test_new` (E3) | 10 | `reserved_test_new` |
| `S_dev_new` (E3) | 5 | `reserved_dev_new` |
| Inventaire seul | 1 | `excluded` |

Les comptages sont lus par blocs de 150 000 lignes en ne conservant que le compteur demandé. Le contexte retient le calendrier connu à l’avance (jours fériés, vacances, grèves) et les bulletins météorologiques disponibles à l’origine ; il est affiché dans l’onglet « Contexte E1 » et transmis au HGB et aux MLP.

## 5. Intégration des modèles E2

Notre objectif était de rendre les modèles développés par E2 directement utilisables dans l’application, sans reproduire leurs calculs ni réentraîner les modèles. Pour cela, nous avons intégré leur interface de prévision dans notre service de routage, afin que l’utilisateur puisse sélectionner un compteur connu, une date et une méthode, puis obtenir les 24 prévisions horaires.

**Méthodes intégrées.**

| Méthode | Utilisation dans l’application |
|---|---|
| HGB | Méthode proposée par défaut, conformément au choix d’E2. |
| MLP A et MLP B | Deux variantes entraînées, sélectionnables séparément ; MLP B reste expérimental. |
| Méthodes de référence | Même heure la semaine précédente, médiane des quatre semaines et comparaison des deux références. |

**Notre démarche et les difficultés rencontrées.** Nous avons associé chaque méthode à son modèle correspondant et adapté les paramètres transmis au moteur E2. Nous avons également intégré les informations contextuelles fournies par E1 et limité l’historique aux mesures autorisées par le protocole. Lorsqu’un modèle refuse un cas, nous affichons les éventuelles prévisions de secours, leur méthode effective et la raison du refus. Les heures sans résultat restent indisponibles.

**Nos vérifications.**

| Cas testé : Grande Armée SE-NO | Résultat observé |
|---|---|
| 31/08/2026, HGB, MLP A et B | 24/24 heures pour chaque méthode, sans repli. MAE locale : 14,2 / 19,8 / 19,9 vélos/h. |
| 15/06/2026, HGB | 24 heures en repli ; MAE locale : 9,1 vélos/h. |
| 09/01/2025, HGB | 13 heures en repli et 11 indisponibles ; MAE locale : 13,2 vélos/h. |

Ces contrôles nous ont permis de vérifier le routage, le fonctionnement des méthodes intégrées et la visibilité des échecs. Les erreurs locales illustrent le comportement de l’application sur des cas précis ; elles ne remplacent pas les scores officiels présentés dans la section 7.

## 6. Intégration des modèles E3

Notre objectif était de rendre les méthodes développées par E3 accessibles pour les nouveaux sites, même lorsque leur historique local est limité. Nous avons intégré ces méthodes dans le service de routage de l’application, sans réentraîner les modèles ni modifier les cas officiels d’E4.

**Notre démarche : un budget fixe par compteur.** Lors de nos échanges avec E3, nous avons identifié que les cas officiels proposaient plusieurs budgets pour un même compteur. Pour respecter le fonctionnement demandé, nous avons créé un catalogue dédié à l’application : 760 cas, 15 couples compteur-site et 5 couples pour chacun des budgets de 24, 72 et 168 heures. Le budget est attribué de manière déterministe et reste identique lorsque l’utilisateur change de date ou de méthode.

**Méthodes intégrées.**

| Méthode | Utilisation dans l’application |
|---|---|
| Chronos-2 gelé et adapté v2 | Calcul à la demande et comparaison avant/après adaptation sur le même historique. |
| Référence locale | Prévision de référence et comparaison avec Chronos-2. |
| Prévisions archivées | Consultation des résultats déjà calculés par E3, pour les cas compatibles, sans relancer l’inférence. |

Les paramètres de l’adaptation de Chronos-2 ont été choisis sur les données de validation, sans réentraîner le modèle. Nous avons conservé les deux variantes afin de permettre leur comparaison dans des conditions identiques.

**Nos vérifications.** Nous avons contrôlé la stabilité des budgets et le fonctionnement des comparaisons sur des cas réels. Le tableau présente les MAE locales obtenues le 1er juillet 2026, en vélos par heure.

| Compteur et budget | Gelé | Adapté v2 |
|---|---:|---:|
| Voie Georges Pompidou SO-NE, 24 h | 57,26 | 46,77 |
| Voie Georges Pompidou NE-SO, 72 h | 13,50 | 12,16 |
| 27 boulevard Davout N-S, 168 h | 5,98 | 6,57 |

Ces essais montrent que l’adaptation peut améliorer ou dégrader la prévision selon le cas. Notre rôle est de garantir une comparaison cohérente et une restitution transparente, et non de sélectionner un nouveau modèle à partir de ces résultats locaux.

## 7. Intégration des évaluations officielles E4

Notre objectif était de rendre les résultats produits par E4 directement accessibles dans ParisPulse, sans demander à l’utilisateur de consulter les fichiers de résultats ni de recalculer les scores.

**Notre démarche d’intégration.** Nous avons développé un service de lecture des résultats officiels et un onglet dédié dans Streamlit. Le service récupère les scores, la couverture des prévisions et les informations sur leur provenance. Nous vérifions la cohérence des fichiers avant leur affichage afin de ne pas présenter des résultats incomplets ou incompatibles.

**Une comparaison adaptée au périmètre choisi.** Nous avons séparé les résultats des sites connus (E2) de ceux des nouveaux sites (E3). Pour E3, l’utilisateur peut filtrer les résultats selon les budgets de 24, 72 ou 168 heures, sans modifier le budget fixe du compteur dans le parcours individuel. Nous proposons deux modes de comparaison :

| Mode | Utilité |
|---|---|
| Chaque méthode sur ses propres cas (`self`) | Consulter les performances de chaque méthode sur les cas qu’elle peut évaluer. La comparaison reste indicative si les populations diffèrent. |
| Cas complets communs (`common_complete`) | Comparer les méthodes sur les mêmes cas complets afin de rendre la comparaison plus équitable. |

**Fiabilité et vérifications.** Nous avons testé les filtres, les populations de comparaison et la gestion des fichiers manquants ou invalides. Une donnée absente n’est jamais remplacée par zéro. Si les résultats d’une équipe ne peuvent pas être chargés, ceux de l’autre restent accessibles lorsqu’ils sont valides.

**Apport de notre équipe.** Cette intégration permet de consulter les performances globales, la couverture et la provenance des résultats dans une interface commune. Nous distinguons ainsi clairement la MAE locale d’un compteur et d’une journée des scores officiels calculés par E4. Notre contribution porte sur leur intégration, leur contrôle et leur restitution, et non sur le calcul scientifique des métriques.

## 8. Interface, graphiques et exports

**Interface.** La barre latérale choisit l’instantané et le périmètre (tout le réseau, sites connus, nouveaux sites). La carte Folium colore les compteurs selon le moteur, et le menu « Compteur et sens » distingue les directions d’un même site. Le calendrier est borné par les mesures réelles, et la date par défaut est la fin de la période de validation, non une date du test réservé. Chaque étude propose quatre onglets : Prévision, Historique disponible, Données manquantes et Contexte E1.

| Écran | Fonctionnalité |
|---|---|
| Barre latérale | Instantané de données, périmètre (tout le réseau, sites connus, nouveaux sites) |
| Carte et menu | Choix du compteur et de son sens |
| Réglages | Date ou cas E4, budget local fixe, méthode, archives E3 |
| Prévision | Courbe, mesures réelles, indicateurs (heures prédites, replis, MAE du cas, temps), erreurs horaires |
| Onglets d’étude | Prévision, Historique disponible, Données manquantes, Contexte E1 |
| Évaluation officielle E4 | Scores, couverture, populations, provenance |
| Export | `cases.csv` et archive ZIP de l’étude |

**Statuts de prévision.** À la suite d’une remarque du professeur demandant de mieux représenter les manques et les échecs, nous distinguons trois statuts.

| Statut | Signification | Représentation |
|---|---|---|
| `ok` | prévision du modèle demandé | ligne continue |
| `fallback` | valeur fournie par la méthode de repli | losange orange superposé |
| `unavailable` / `error` | aucune valeur prévue | bande séparée, croix rouge |

Une prévision indisponible n’est jamais tracée à zéro, et l’infobulle indique le statut, la méthode réellement utilisée et la raison. Une observation manquante est différente : la prévision existe, mais l’heure n’est pas évaluable. La MAE locale est calculée sur les seules heures où prévision et observation existent ; une heure absente n’est jamais comptée comme une erreur nulle.

**Exports.** L’utilisateur peut télécharger deux fichiers.

| Export | Contenu |
|---|---|
| `cases.csv` | une ligne décrivant le cas, au format E4 |
| archive ZIP de l’étude | manifeste, prévisions et cas ; coûts de calcul s’ils sont disponibles ; observations et erreurs si les mesures sont révélées |

Le manifeste indique notamment l’équipe de prévision, la source, le délai de publication et le décompte des statuts. Un export sans évaluation ne contient aucune mesure cible, ce que vérifient les tests.

## 9. Tests et validation

Afin de garantir le bon fonctionnement de notre application, nous avons réalisé des tests automatisés et des vérifications manuelles sur des cas réels.

### 9.1 Validation fonctionnelle

| Fonctionnalité testée | Résultat obtenu |
|---|---|
| Prévisions HGB et MLP | 24/24 heures prédites sans repli |
| Gestion des replis | Méthode de secours et avertissements correctement affichés |
| Prévision incomplète | 13 heures prédites et 11 heures signalées comme indisponibles |
| Chronos-2 gelé et adapté | Comparaison réalisée sur le même historique |
| Évaluation E4 | Filtres et affichage des résultats validés |
| Export ZIP | Présence des fichiers attendus vérifiée |

Ces vérifications nous ont permis de contrôler les situations de réussite, mais également les cas d’échec et de données manquantes.

### 9.2 Tests automatisés et reproductibilité

La suite complète du projet compte **570 tests réussis**, dont **157 consacrés à l’application**.

Nous avons également vérifié l’installation et le lancement depuis une nouvelle copie du dépôt sous Windows. Les tests ont réussi. Seuls quelques écarts de formatage du code restent signalés par Ruff.

## 10. Difficultés techniques et solutions

| Difficulté | Conséquence | Solution retenue |
|---|---|---|
| Composants des autres équipes évoluant en parallèle | conflits, régressions | branches dédiées, PR, *cherry-pick* ciblé, tests avant fusion |
| Fichier de comptages de 414 Mo | lenteur à chaque interaction | lecture par blocs d’un seul compteur, mise en cache |
| Premier calcul Chronos-2 long (environ 109 s) | attente en démonstration | calcul préalable, poids conservés en cache |
| PyTorch requis dès l’import | échec du démarrage | installation par `./run.sh demo`, prérequis documenté |
| État des widgets effacé par Streamlit | perte du compteur et de la prévision | onglets principaux exécutés à chaque interaction |
| Budget E3 variable selon la date | historiques inégaux | budget fixe par couple compteur-site |
| Repli silencieux | fausse réussite du modèle principal | libellés « Repli de… », raison traduite, symbole dédié |
| Valeurs absentes | tracées ou comptées à zéro | valeurs manquantes conservées, mention « non disponible » |

## 11. Limites et perspectives

### 11.1 Limites scientifiques

1. **Un score local n’est pas un résultat scientifique :** seuls les scores E4, calculés sur des populations de cas, permettent de comparer des méthodes.
2. **Validation seulement :** les scores officiels portent sur la période de validation. Le test final (1er octobre au 14 novembre 2026) est réservé, et les résultats de test publiés par E2 restent à confirmer par E4.
3. **Optimisme probable de l’adaptation v2,** dont les poids ont été choisis sur les cas qui servent à l’évaluer.
4. **Faibles effectifs pour les nouveaux sites :** cinq compteurs évaluables, sans référence locale dans les scores E3 ; les gains observés ne sont pas généralisables.
5. **MLP B expérimental,** sans score officiel E4 de validation.

### 11.2 Limites techniques

1. **Révélation automatique des observations :** prévision et mesures s’affichent ensemble juste après le calcul, alors que le cadrage prévoyait une révélation à la demande. La prévision reste calculée sans les cibles.
2. **Accès à certains cas du test réservé :** 450 des 760 cas de l’application concernent des sites `S_test_new`.
3. **Contraintes d’installation :** PyTorch est obligatoire au démarrage, et le premier calcul Chronos-2 exige un accès réseau si les poids ne sont pas en cache.
4. **Réinitialisations d’état :** un changement de périmètre réinitialise le compteur sélectionné, et le filtre de budget E3 revient à 24 h après un passage par « Sites connus ».

### 11.3 Limite actuelle et évolution vers un mode prospectif

Notre application fonctionne actuellement à partir de l’instantané `hist-20261117`, dont les données s’arrêtent au 14 novembre 2026. Le calendrier de sélection est limité à la dernière journée comportant des observations réelles pour le compteur sélectionné.

Cette approche permet de rejouer des situations historiques, de comparer les prévisions aux observations et d’évaluer le comportement des modèles. Cependant, elle limite actuellement l’utilisation de l’application à un cadre rétrospectif.

Une évolution envisagée consiste à distinguer deux modes d’utilisation :

- **Mode rétrospectif :** prévoir une journée passée et comparer les résultats aux observations réelles.
- **Mode prospectif :** prévoir les 24 prochaines heures au-delà de la dernière journée observée, sans calculer d’erreur tant que les observations cibles ne sont pas disponibles.

Pour mettre en place cette évolution, nous devrons :

- actualiser régulièrement les comptages et les données contextuelles fournis par E1 ;
- adapter le calendrier de sélection pour autoriser les dates futures ;
- vérifier la disponibilité des entrées nécessaires aux modèles E2 et E3 ;
- conserver les contraintes de causalité, les budgets fixes et le délai de publication ;
- adapter l’affichage et les exports lorsque les observations réelles ne sont pas encore disponibles.

Cette évolution permettrait de passer d’un outil d’expérimentation et d’évaluation à un outil de prévision opérationnelle, sans compromettre la fiabilité des résultats ni les contraintes scientifiques du projet.

## 12. Conclusion

Notre travail a permis de réunir les contributions des quatre autres équipes dans une application interactive, fiable et documentée. Nous avons accordé une attention particulière à l’intégration des modèles, à la gestion des échecs, à la lisibilité des résultats et à la reproductibilité.

Ce projet nous a également permis de renforcer nos compétences techniques et collaboratives. Une évolution majeure serait désormais le passage à un mode prospectif, permettant d’utiliser ParisPulse comme un véritable outil de prévision opérationnelle.
