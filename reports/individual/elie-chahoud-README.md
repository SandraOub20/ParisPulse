# Journal individuel — Équipe 5 (E5)

**Nom :** Elie Chahoud
**Projet :** ParisPulse — Data Science
**Équipe :** E5 — Application et passage à l'échelle
**Branche :** `Team5-elie-passage-echelle`
**Pull Request :** #73 vers `dev` (ouverte, en attente de revue, non fusionnée)
**Date de mise à jour :** 29 novembre 2026

---

> **Comment ce journal a été écrit.** Je n'ai pas tenu ce journal au jour le jour. Je l'ai
> reconstruit à partir du 25 novembre, en m'appuyant sur l'historique Git, les journaux de
> session et les fichiers de résultats. La chronologie datée se trouve en annexe.
>
> **Utilisation de Claude Code.** J'ai défini ce qu'il fallait faire, donné les consignes,
> vérifié et parfois contesté les résultats, et validé chaque expérience avant son lancement.
> Claude Code m'a aidé à écrire le code et les tests, à lancer les mesures, à analyser les
> résultats et à rédiger la documentation. Je ne prétends donc pas avoir écrit chaque ligne
> moi-même.

---

## 1. Contexte et objectifs

Le sujet posait une question simple à l'équipe 5 : comment transformer l'étude en un outil
utilisable sur tout le réseau de compteurs vélo ? On attendait de nous un parcours complet,
une organisation claire des calculs, une couverture visible et des choix justifiés.

Les autres membres de l'équipe ont développé l'application Streamlit. Elle permet à un
utilisateur de choisir **un compteur et une date**, puis d'obtenir une prévision.

Ma partie était différente. J'ai construit la **couche « réseau et lots »** : des modules
capables de traiter **tous les compteurs à la fois**, avec les mêmes modèles, les mêmes
filtres et les mêmes contrôles que l'application. Je me suis appuyé sur le fichier
`src/app/service.py` de l'équipe, sans jamais le modifier.

Concrètement, je voulais :

- appeler toutes les méthodes de prévision des équipes 2 et 3 au même endroit ;
- choisir automatiquement la bonne méthode pour chaque compteur ;
- montrer quels compteurs reçoivent une prévision, et pourquoi les autres n'en reçoivent pas ;
- mesurer le temps de calcul et la mémoire quand on traite beaucoup de cas ;
- justifier mes choix par des expériences ;
- intégrer le tout dans l'application finale de l'équipe.

L'interface, la carte, l'évaluation officielle E4, l'export, les modèles et les données ne
faisaient pas partie de mon travail.

## 2. Organisation générale de mon code

J'ai développé dix modules dans `src/app/`. Chacun a un rôle précis :

| Module | À quoi il sert |
|---|---|
| `orchestration.py` | Point d'entrée unique pour demander une prévision |
| `routing.py` | Choisit la méthode à utiliser pour chaque compteur |
| `coverage.py` | Vérifie, compteur par compteur, si une prévision est possible |
| `coverage_report.py` | Produit le rapport de couverture au format demandé |
| `coverage_app.py` | Affiche la couverture dans une petite application Streamlit |
| `batch.py` | Traite beaucoup de cas d'un coup |
| `benchmark_scale.py` | Mesure le temps et la mémoire |
| `method_selection.py` | Compare deux méthodes de prévision (expérience) |
| `workflow.py` | Montre le parcours complet sur quelques exemples |
| `cache_experiment.py` | Teste l'intérêt d'un cache (expérience isolée) |

Les deux derniers modules d'expérience (`method_selection.py` et `cache_experiment.py`) ne
sont pas utilisés par l'application. Ils servent seulement à répondre à des questions.

Une règle m'a guidé partout : **une heure qu'on ne sait pas prévoir reste vide**. Elle n'est
jamais remplacée par zéro. De même, quand une prévision est impossible, le code ne plante
pas : il renvoie un statut et une raison claire.

## 3. Un point d'entrée unique pour les prévisions

J'ai d'abord développé `orchestration.py`. Son rôle est d'offrir **une seule fonction** pour
demander une prévision, quelle que soit la méthode : `request_forecast`.

Cette fonction :

1. vérifie que la méthode existe et qu'elle convient au type de compteur ;
2. vérifie qu'elle est bien installée sur la machine ;
3. ne garde que les données qui étaient publiées avant le moment de la prévision, pour ne
   pas « tricher » avec le futur ;
4. lance le calcul ;
5. contrôle que les 24 heures prévues sont valides.

Le module contient aussi un **catalogue** des méthodes disponibles : HGB, MLP A et MLP B,
les deux références simples de l'équipe 2, Chronos-2 gelé et adapté de l'équipe 3 (calculés
sur le moment ou relus dans des fichiers déjà produits), et TimesFM relu dans des fichiers.

Au départ, ce module s'appelait `service.py`. Je l'ai renommé lors de l'intégration (voir
section 11).

Ces comportements sont vérifiés par `tests/test_app_orchestration.py`.

## 4. Choisir la bonne méthode pour chaque compteur

### Ce que j'ai fait

J'ai développé `routing.py`. Pour chaque compteur, il essaie plusieurs méthodes dans un ordre
fixé. Si la première ne fonctionne pas, il passe à la suivante. On appelle cela un
**repli**.

| Type de compteur | Ordre essayé |
|---|---|
| Compteur déjà connu | HGB → médiane sur 4 semaines → valeur de la semaine précédente |
| Nouveau compteur | Chronos-2 adapté → Chronos-2 gelé → mêmes méthodes relues dans des fichiers |

Avant même de calculer, une méthode est écartée si :

- elle n'est pas installée ;
- une donnée nécessaire manque ;
- l'historique est trop court (moins de 168 heures pour l'équipe 2) ;
- l'historique est trop ancien (dernière mesure il y a plus de 168 heures).

À chaque fois, le code note la raison. On peut donc toujours expliquer pourquoi une méthode
a été choisie ou refusée.

### Comment la règle a évolué

J'ai fait évoluer ce choix en quatre versions :

- **v0.1 :** première version avec replis, utilisée pour mes mesures de temps de calcul.
- **v0.2 :** lors d'une relecture, j'ai découvert qu'un compteur arrêté depuis des mois
  recevait quand même une prévision « complète », fabriquée à partir de vieilles semaines.
  J'ai donc ajouté un **contrôle de fraîcheur** de 168 heures. Quatre à cinq compteurs ont
  changé de statut.
- **v0.3 :** j'ai placé la médiane avant la valeur de la semaine précédente, suite à mon
  expérience de comparaison (section 7).
- **v0.4 :** lors de l'intégration, j'ai placé HGB en tête pour les compteurs connus (choix
  par défaut de l'équipe 2 et de l'application) et Chronos-2 adapté en tête pour les nouveaux
  compteurs (choix de l'équipe 3).

### Ce que j'ai vérifié

Sur les données réelles, HGB est bien choisi pour un compteur connu.

J'ai aussi testé un cas concret : le compteur **« 39 quai François Mauriac NO-SE »**, arrêté
depuis début juillet. Pour le 31 août, mon code le refuse avec la raison
`stale_history:age=1320h`. Autrement dit : la dernière mesure date de 1 320 heures, bien
au-delà de la limite de 168 heures. Aucune prévision n'est inventée.

> Petite précision : dans le rapport de couverture, ce même compteur apparaît avec
> 1 344 heures. La différence de 24 heures vient simplement d'une heure de départ décalée
> d'un jour entre les deux calculs. J'ai revérifié ce point le 29 novembre.

Selon le rapport de l'équipe, la fonction HGB de l'application, appelée directement en
dehors de l'interface, produit quand même 24 heures pour ce cas. Dans l'interface, la date
est simplement désactivée. Je n'ai pas revérifié ce point moi-même.

**Limite importante :** cet ordre et ces seuils sont **provisoires**. Ni l'équipe 4 ni le
professeur ne les ont validés.

Tests : `tests/test_app_routing.py` et `tests/test_app_integration_dev.py`.

## 5. Rendre la couverture du réseau visible

### Ce que j'ai fait

La couverture répond à une question simple : **combien de compteurs reçoivent réellement une
prévision complète de 24 heures ?**

J'ai développé `coverage.py` pour suivre chaque compteur étape par étape : est-il dans
l'inventaire ? A-t-il des mesures ? Assez de mesures ? Des mesures récentes ? Une méthode
utilisable ? Et enfin, une prévision a-t-elle vraiment été produite ?

Je ne compte un compteur comme couvert **que si la prévision existe vraiment**. Avoir une
méthode « utilisable » ne suffit pas.

`coverage_report.py` produit ensuite un fichier `coverage.csv` au format exact demandé par le
projet, plus un rapport lisible et un fichier qui décrit comment le résultat a été obtenu.
Enfin, `coverage_app.py` affiche tout cela dans une **application Streamlit séparée**, avec
une carte et la raison de chaque refus. Je ne l'ai pas ajoutée à l'interface principale, car
elle appartient à d'autres membres.

J'ai ajouté deux statuts qui n'existaient pas dans le contrat du projet : `out_of_scope`
(compteur exclu de l'étude) et `stale_history` (compteur arrêté).

Tests : `tests/test_app_coverage.py`, `tests/test_app_coverage_report.py` et
`tests/test_app_coverage_app.py`.

### Résultats

J'ai calculé la couverture pour les 113 compteurs, à trois dates différentes, avant et après
l'intégration. J'ai recompté ces chiffres moi-même dans les fichiers le 29 novembre.

| Date | Compteurs couverts avant | Compteurs couverts après | Nouveaux compteurs couverts |
|---|---:|---:|---:|
| 30/06/2026 | 95 | **100** | 0 → 5 |
| 31/08/2026 | 93 | **98** | 0 → 5 |
| 12/11/2026 | 92 | **107** | 0 → 15 |

Le gain principal concerne les **nouveaux compteurs**. Avant l'intégration, aucun n'était
couvert. Sur les 429 cas calculés, **75 cas étaient « indisponibles »**, faute de résultat
de l'équipe 3 correspondant. Après l'intégration, **ces 75 cas sont tous complets**, grâce à
Chronos-2 adapté v2, désormais installé et branché. Ce gain vient donc surtout du
branchement de la méthode, pas d'un nouveau modèle.

Les 280 cas de compteurs connus sont aussi passés d'un résultat obtenu par repli à un
résultat complet avec HGB. Les autres statuts n'ont pas changé : 60 cas sans données,
11 cas de compteurs arrêtés (trois compteurs, arrêtés depuis 404 à 6 360 heures) et 3 cas
hors étude.

Le calcul a duré 235,4 secondes. Je n'ai pas vérifié que l'ordinateur ne s'est pas mis en
veille pendant ce temps.

## 6. Traiter beaucoup de cas et mesurer le passage à l'échelle

### Ce que j'ai fait

J'ai développé `batch.py` pour traiter une longue liste de cas. Si un cas échoue, les autres
continuent normalement.

La question était la suivante : vaut-il mieux relire le gros fichier de mesures (414 Mo) pour
chaque cas, ou le lire **une seule fois** pour tout le lot ? J'ai écrit `benchmark_scale.py`
pour le mesurer.

Conditions : première version du routage, méthode simple de l'équipe 2, un seul ordinateur
(8 cœurs, 15,8 Go de mémoire), une seule date, deux ou trois répétitions par mesure.

### Résultats

| Nombre de cas | Cas par cas | Lecture unique | Gain | Mémoire (cas par cas / lecture unique) |
|---:|---:|---:|---:|---:|
| 10 | 35,53 s | 8,96 s | 4,0× | 170,5 / 675 Mo |
| 25 | 100,40 s | 9,65 s | 10,4× | 172 / 676 Mo |
| 50 | 281,84 s | 10,78 s | **26,1×** | 173,9 / 675 Mo |
| 112 | non mesuré | 14,18 s | – | – / 674,5 Mo |

(Valeurs médianes. Les fourchettes complètes figurent dans `E5-scalabilite-mesures.json`.)

La lecture unique est **jusqu'à 26 fois plus rapide**, car la lecture du fichier prend la
majorité du temps (8,19 s sur 9,70 s lors d'une mesure détaillée à 25 cas). En contrepartie,
elle utilise **environ quatre fois plus de mémoire**, car tout l'historique est chargé.

J'ai aussi vérifié que les deux façons de faire donnent **exactement les mêmes prévisions** :
600 lignes identiques à 25 cas.

J'ai écarté deux mesures perturbées. Je n'ai pas réussi à expliquer la grande variation du
temps « cas par cas » à 50 cas.

**Ma conclusion :** la lecture unique est préférable à partir de 10 cas. Pour l'usage
interactif, la lecture par compteur suffit.

**Limites :** je n'ai pas établi à partir de combien de cas la lecture unique devient
rentable (une seule mesure à 2 cas, non répétée et absente des fichiers déposés). Je n'ai pas
refait ces mesures avec HGB ou Chronos-2 après l'intégration.

Tests : `tests/test_app_batch.py` et `tests/test_app_benchmark.py`.

## 7. Comparer deux méthodes pour justifier un choix

### La question

L'équipe 2 propose deux méthodes simples : reprendre la valeur de la même heure la semaine
précédente, ou prendre la médiane des quatre dernières semaines. Laquelle placer en premier
dans mon routage ?

### Comment je l'ai fait

J'ai développé `method_selection.py`. Il applique les deux méthodes aux **mêmes 6 014 cas**
de la période de validation (juillet–août 2026), dans les mêmes conditions. J'ai **fixé la
règle de décision avant de calculer** : la médiane ne serait choisie que si elle était
nettement meilleure, avec une marge statistique (intervalle de confiance à 95 %).

### Résultats

| Méthode | Erreur moyenne (MAE) | RMSE | Biais |
|---|---:|---:|---:|
| Semaine précédente | 29,75 | 53,67 | +2,15 |
| Médiane sur 4 semaines | **27,01** | **47,02** | +8,15 |

La médiane réduit l'erreur de **2,73 vélos par heure** (intervalle de confiance
[−3,22 ; −2,29]). Elle est meilleure sur 91 compteurs sur 95. Le résultat reste le même si
l'on retire les compteurs arrêtés. Je l'ai donc placée en premier dans la version v0.3.
Depuis la v0.4, ces deux méthodes servent de replis après HGB.

### Limites

- La médiane a tendance à **surestimer** : son biais est environ quatre fois plus élevé.
- Le test ne porte que sur un été.
- Ce n'est pas un score officiel de l'équipe 4.
- Je n'ai **pas testé ce choix sur des cas indépendants**, comme le demandait le sujet.

J'ai aussi commis une erreur de procédure : un premier calcul a été lancé trop tôt, avant
que j'aie validé les garde-fous. Je l'ai fait arrêter vers 500 cas, sans qu'aucun score ne
soit produit. Le vrai calcul a été relancé après ma validation.

Tests : `tests/test_app_method_selection.py`.

## 8. Démontrer le parcours complet

J'ai développé `workflow.py` pour montrer, sur des exemples concrets, tout le chemin d'une
prévision : choix du compteur, lecture des données, contrôle, couverture, choix de la
méthode, calcul, vérification et explication en clair. Le parcours s'arrête avant la
comparaison avec les vraies mesures.

J'ai préparé sept scénarios et je les ai rejoués sur la version finale :

| Scénario | Résultat |
|---|---|
| R1 – compteur connu, données récentes | Prévision complète avec HGB |
| R2 – compteur connu arrêté | Refusé (données trop anciennes) |
| R3 – nouveau compteur | Prévision complète avec Chronos-2 adapté |
| R4 – nouveau compteur avec erreur enregistrée | Refusé (données indisponibles) |
| R5 – nouveau compteur sans données | Refusé (données indisponibles) |
| R6 – méthode indisponible | Désormais complète, car Chronos-2 est maintenant installé |
| R7 – compteur hors étude | Exclu, avec la raison affichée |

Ces exemples ont été choisis pour illustrer les différents cas, ils ne sont pas
représentatifs du réseau. Les situations que la version finale ne reproduit plus (résultat
relu dans un fichier, méthode indisponible) restent vérifiées par des tests.

Tests : `tests/test_app_workflow.py`.

## 9. Tester un cache

### La question

Un **cache** consiste à garder en mémoire un résultat déjà calculé pour ne pas le refaire.
Je voulais savoir si cela valait la peine. J'ai testé trois types de cache dans
`cache_experiment.py` :

- **C1 :** l'historique déjà découpé par compteur ;
- **C2 :** la prévision finale déjà calculée ;
- **C3 :** un index des résultats de l'équipe 3.

J'avais fixé une règle à l'avance : le cache devait diviser le temps au moins par deux,
donner exactement les mêmes résultats et se vider correctement quand les données changent.

### Ce qui s'est passé

Ma **première tentative a échoué** : l'ordinateur s'est mis en veille pendant environ deux
heures, ce qui a faussé tous les temps. Je n'en ai tiré aucune conclusion. Après quelques
corrections, j'ai relancé une seule fois l'expérience, avec succès.

| Cache testé | Sans cache | Avec cache | Temps restant |
|---|---:|---:|---:|
| C1, un compteur | 3,497 s | 0,0025 s | 0,07 % |
| C2, même cas | 0,121 s | 0,0116 s | 9,6 % |
| C1, 25 cas | 9,313 s | 1,788 s | 19,2 % |
| C2, 25 cas | 9,313 s | 0,248 s | 2,7 % |
| C3, 15 cas | 0,925 s | 0,095 s | 10,3 % |

Les résultats étaient identiques avec et sans cache dans tous les cas vérifiés. Le cache C1
occupe 110,1 Mo sur le disque.

### Pourquoi je ne l'ai pas intégré

Les trois caches respectent ma règle. Pourtant, j'ai décidé de **ne pas les intégrer**, car
ils présentent encore des risques :

- C2 ne détecte pas un changement dans le code des équipes 2 et 3. Il pourrait donc servir
  une prévision devenue fausse.
- Vérifier à chaque fois que le fichier de 414 Mo n'a pas changé prendrait du temps, et je ne
  l'ai pas mesuré. Ce temps pourrait annuler le gain.
- La mesure a été faite sur un seul ordinateur, une seule date et 25 cas.
- Le choix de l'endroit où stocker le cache devrait être fait avec les autres équipes.

Un gain de vitesse ne suffit pas pour intégrer un outil : il faut aussi être sûr qu'il ne
renvoie jamais de résultat périmé.

Tests : `tests/test_app_cache_experiment.py`.

## 10. Tests automatisés

J'ai écrit **171 tests** répartis dans onze fichiers :

| Fichier | Tests |
|---|---:|
| `test_app_orchestration.py` | 15 |
| `test_app_routing.py` | 27 |
| `test_app_coverage.py` | 21 |
| `test_app_coverage_report.py` | 13 |
| `test_app_coverage_app.py` | 3 |
| `test_app_batch.py` | 13 |
| `test_app_benchmark.py` | 11 |
| `test_app_method_selection.py` | 22 |
| `test_app_workflow.py` | 16 |
| `test_app_cache_experiment.py` | 24 |
| `test_app_integration_dev.py` | 6 |
| **Total** | **171** |

Le fichier `test_app_integration_dev.py` est particulièrement important. Il vérifie, sur les
vraies données, que **mon code donne exactement les mêmes prévisions que l'application de
l'équipe** :

- identiques pour HGB, MLP A et les résultats relus de l'équipe 3 ;
- égales à 0,000001 près pour Chronos-2 calculé sur le moment.

Ces tests ne s'exécutent que si les données du projet sont installées.

Le 29 novembre, j'ai relancé **toute la suite de tests du dépôt**, toutes équipes
confondues :

- **740 tests réussis** ;
- **0 échec** ;
- **1 test ignoré** : il ne s'exécute que lorsque Chronos n'est pas installé.

L'exécution a pris 164,9 secondes. Lors de l'intégration du 28 novembre, l'outil de contrôle
de style Ruff ne signalait aucune erreur sur mes fichiers. Je ne l'ai pas relancé pour ce
journal.

## 11. Intégration dans l'application de l'équipe

Le 28 novembre, l'application de l'équipe était terminée. J'ai alors branché mon travail
dessus. Ma règle était simple : **ne modifier aucun fichier appartenant à un autre membre**.

J'ai rencontré plusieurs difficultés :

- **Deux fichiers avec le même nom.** L'équipe avait créé son propre `service.py`, différent
  du mien. J'ai renommé le mien en `orchestration.py` et je l'ai relié aux fonctions de
  l'équipe, au lieu de modifier leur fichier.
- **Une vraie erreur corrigée.** Mon code lisait les résultats de l'équipe 3 dans l'ordre des
  fichiers. Avec les sept fichiers présents sur `dev`, un cas aurait reçu le résultat
  « Chronos-2 adapté v1 » au lieu de « Chronos-2 gelé ». J'ai corrigé cela : chaque résultat
  est maintenant choisi par son identifiant de méthode.
- **Des changements chez les autres équipes.** L'équipe 2 avait supprimé une constante que
  j'utilisais (`MIN_HISTORY_HOURS`, commit `857ef58`). Je l'ai remplacée par une valeur
  équivalente tirée de leur code. HGB et MLP plantaient quand un fichier de contexte
  manquait : désormais, la méthode est écartée avant le calcul, avec une raison claire.
- **L'environnement.** La version finale a besoin de PyTorch. J'ai installé le groupe de
  dépendances correspondant (`dl`).
- **Les mises en veille de Windows.** Elles ont faussé une mesure de couverture (2 373 s) et
  ma première expérience de cache. J'ai écarté ces mesures plutôt que de les interpréter.

## 12. Travail avec Git et GitHub

J'ai d'abord examiné la branche commune `dev`, sans rien modifier. Elle comptait
216 nouveaux commits depuis mon point de départ. J'ai ensuite créé ma branche personnelle
`Team5-elie-passage-echelle` à partir de `dev`. Je n'ai pas intégré le travail de la branche
`Team5-fiabilité`, qui n'était pas encore fusionné dans `dev`.

Mes commits sur cette branche :

- `9d57b00` (28/11) : mon code, mes tests et mes résultats intégrés à l'application ;
- `002972d` (29/11) : mon bilan de contribution ;
- `e19e7c0` (29/11) : la version précédente de ce journal.

J'ai vérifié que les deux premiers commits **ajoutent 71 fichiers sans modifier ni supprimer
aucun fichier existant**.

J'ai proposé ce travail à l'équipe dans la **Pull Request #73**. Le 29 novembre, elle était
ouverte et sans conflit, mais **pas encore relue ni fusionnée**.

## 13. Limites et points encore ouverts

Je préfère être clair sur ce qui reste à faire :

- Mon ordre de méthodes et mes seuils sont **provisoires** : ni l'équipe 4 ni le professeur
  ne les ont validés.
- Il reste une **incohérence non corrigée** (notée I1) : pour les scénarios R4 et R5, la
  couverture refuse le cas, alors que le routage seul renvoie une erreur ou une
  indisponibilité. Le résultat est le même pour l'utilisateur (pas de prévision), mais le
  message diffère.
- Mon choix de méthode n'a pas été testé sur des cas indépendants, ni sur les nouveaux
  compteurs réservés au test final.
- Les mesures de temps de calcul n'ont pas été refaites avec HGB et Chronos-2.
- Les prévisions de la date du 12 novembre tombent dans la période réservée au test final
  (du 1er octobre au 14 novembre). Je les ai produites sans regarder les vraies mesures et
  sans calculer de score.
- Aucun retour d'un autre membre sur mon travail n'est documenté.
- Comme ce journal a été reconstruit après coup, les dates des journées J1 à J3 et mon
  activité entre le 10 et le 24 novembre ne sont pas documentées.

## 14. Bilan de mes réalisations

| Contribution | Ce que j'ai réalisé |
|---|---|
| Point d'entrée unique | Une seule fonction pour toutes les méthodes E2 et E3 |
| Choix de méthode | Quatre versions, avec replis et raisons expliquées |
| Couverture | Jusqu'à 107 compteurs sur 113 couverts, dont 15 nouveaux sites |
| Traitement par lots | Jusqu'à 26 fois plus rapide, avec environ 4 fois plus de mémoire |
| Comparaison de méthodes | Médiane meilleure de 2,73 vélos/h, mais biais plus élevé |
| Démonstration | Sept scénarios expliqués de bout en bout |
| Cache | Trois prototypes testés, non intégrés pour des raisons de fiabilité |
| Intégration | Branchement sans modifier le code des autres, une erreur réelle corrigée |
| Tests | 171 tests ; suite complète : 740 réussis, 0 échec, 1 ignoré |
| Publication | Pull Request #73, en attente de revue |

## 15. Ce que j'ai appris

Ce projet m'a montré qu'un bon outil ne se limite pas à produire des prévisions. Il doit
aussi **dire clairement quand il ne peut pas répondre**, et pourquoi. C'est pour cela que
mon code ne remplace jamais une valeur manquante par zéro.

J'ai appris à **fixer une règle avant de mesurer**, pour ne pas choisir après coup le
résultat qui m'arrange. J'ai aussi appris à **écarter une mesure faussée** plutôt qu'à
l'interpréter, comme lors des mises en veille de l'ordinateur.

L'expérience du cache m'a appris qu'un outil plus rapide n'est pas forcément un meilleur
outil : s'il risque de renvoyer un résultat périmé, il ne faut pas l'intégrer.

Enfin, l'intégration m'a appris à travailler avec le code des autres sans le modifier, à
m'adapter à leurs changements et à vérifier sur des données réelles que mes résultats
correspondent aux leurs.

Sur le plan technique, j'ai progressé en Python, en pandas, en tests automatisés, en mesure
de performance, en méthode expérimentale et en travail collaboratif avec Git et GitHub.

---

## Références

**Mon code** (`src/app/`) : `orchestration.py`, `routing.py`, `coverage.py`,
`coverage_report.py`, `coverage_app.py`, `batch.py`, `benchmark_scale.py`,
`method_selection.py`, `workflow.py`, `cache_experiment.py`.

**Mes tests** (`tests/`) : `test_app_orchestration.py`, `test_app_routing.py`,
`test_app_coverage.py`, `test_app_coverage_report.py`, `test_app_coverage_app.py`,
`test_app_batch.py`, `test_app_benchmark.py`, `test_app_method_selection.py`,
`test_app_workflow.py`, `test_app_cache_experiment.py`, `test_app_integration_dev.py`.

**Mes résultats** (`reports/experiments/`) :

- couverture : `E5-couverture-dev/` (après intégration) et `E5-couverture/` (avant) ;
- passage à l'échelle : `E5-scalabilite.md`, `E5-scalabilite-mesures.json`,
  `E5-scalabilite-journal.jsonl`, `E5-scalabilite-log.txt` ;
- comparaison de méthodes : `E5-SELECT-001.md`, `E5-selection/` ;
- cache : `E5-CACHE-001.md`, `E5-cache/` (tentative invalide), `E5-cache-rerun/` ;
- parcours : `E5-workflow-demo-dev/` (après intégration) et `E5-workflow-demo/` (avant).

**Mes autres documents** (`reports/individual/`) : rapport technique
`E5-application-passage-echelle-rapport-final.md`, présentation `elie-chahoud-README.md`,
bilan `elie-chahoud-bilan-E5.md`.

**Travail des autres que j'ai réutilisé sans le modifier :**

- équipe 1 : les données et l'inventaire des compteurs (`hist-20261117`) ;
- équipe 2 : les méthodes simples, HGB et MLP ;
- équipe 3 : Chronos-2 gelé et adapté, et ses résultats enregistrés ;
- équipe 4 : les cas de test et le cadre d'évaluation (`proto-v1`) ;
- équipe 5 : l'interface et `service.py` (Sandra Oubakouk, Emmanuelle Nguyen), l'évaluation
  E4 dans l'interface (Giovanni, Sandra Oubakouk), le guide `src/app/README.md` (plusieurs
  auteurs), la structure du dépôt (Emmanuelle Nguyen).

**Pull Request :** https://github.com/SandraOub20/ParisPulse/pull/73

---

## Annexe — Chronologie

Les heures indiquent quand un événement a été enregistré. Elles ne mesurent pas mon temps de
travail.

| Date | Étape | Résultat |
|---|---|---|
| 10/11 | Copie locale du dépôt | Aucune contribution E5 prouvée ce jour-là |
| 10/11 – 24/11 | Aucune activité documentée | À compléter |
| 24/11, 10:33 | Création de la branche et choix du périmètre | Rôle fixé : application et passage à l'échelle |
| 24/11, 10:48 | Point d'entrée unique | 10 tests réussis |
| 24/11, 10:56 | Routage v0.1 | 22 tests réussis |
| 24/11, 11:00 | Couverture du réseau | 36 tests réussis |
| 24/11, 14:52 | Traitement par lots et mesures | Gain de 4× à 26× ; 60 tests E5 |
| 24/11, 15:27 | Relecture, contrôle de fraîcheur (v0.2) | 74 tests réussis |
| 24/11, 15:36 | Rapport de couverture | 429 lignes ; 87 tests réussis |
| 24/11, 15:53 | Préparation de la comparaison de méthodes | Calcul lancé trop tôt, arrêté sans score ; 109 tests E5 |
| 24/11, 18:22 | Comparaison réelle | Médiane meilleure de 2,73 vélos/h |
| 24/11, 18:54 | Routage v0.3 | Mesure de durée faussée par une veille ; 116 tests E5 |
| 24/11, 19:47 | Parcours sur sept scénarios | Incohérence I1 découverte ; 132 tests E5 |
| 24/11, 19:59 | Première expérience de cache | Invalide (veille de deux heures) ; 151 tests E5 |
| 25/11, 14:19 | Relance du cache | Réussie, cache non intégré ; 156 tests E5 |
| 25/11, 14:27 | Rapport technique | 379 tests réussis dans le dépôt |
| 28/11 | Intégration à `dev` | 740 réussis, 0 échec, 1 ignoré |
| 28–29/11 | Publication | Commits `9d57b00`, `002972d`, Pull Request #73 |
| 29/11 | Première version de ce journal | Commit `e19e7c0` |
