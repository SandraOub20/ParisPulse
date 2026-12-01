# Journal individuel - Elie Chahoud (équipe 5, application et passage à l'échelle)

Auteur : Elie Chahoud

Date de dernière mise à jour : 29/11/2026

Format : [doc/templates/journal.md](../../doc/templates/journal.md). Entrées dans l'ordre chronologique, suivies de sections courtes : organisation du code, tests, reproduction, incohérences et limites, suites proposées, activités transversales et empreintes du code. Branche `Team5-elie-passage-echelle`, proposée dans la [Pull Request #73](https://github.com/SandraOub20/ParisPulse/pull/73) vers `dev`. Le détail de chaque mesure est dans les fiches `reports/experiments/E5-*`. Données réelles : instantané E1 `hist-20261117`, sauf mention « synthétique ».

> **Journal reconstruit après coup.** Je n'ai pas tenu ce journal au jour le jour. Je l'ai reconstruit à partir du 25/11/2026 avec l'historique Git, les journaux de session et les fichiers de résultats. Les heures indiquées sont celles des événements enregistrés : elles ne mesurent pas mon temps de travail. Les nombres de tests donnés à chaque étape viennent des journaux de session (hors dépôt) ; seul le total final de 171 tests a été recompté le 29/11.
>
> **Utilisation de Claude Code.** J'ai fixé le périmètre, donné les consignes, relu et parfois contesté les résultats, et validé chaque expérience avant son lancement. Claude Code m'a aidé à écrire le code et les tests, à lancer les mesures, à analyser les résultats et à rédiger. Je ne prétends pas avoir écrit chaque ligne moi-même. Claude Code est un outil : il n'est ni auteur ni propriétaire du projet.

**Ma part dans l'équipe 5.** Le sujet demande : « Comment transformer cette étude en outil utilisable sur le réseau ? » (parcours complet, orchestration des calculs, couverture visible, choix justifiés). Il demande aussi de mesurer l'effet de l'extension sur l'attente et la mémoire, d'examiner le précalcul et les caches, et de tester la règle de choix « sur des cas qui n'ont pas servi à la choisir ». L'application Streamlit de l'équipe traite un compteur et une date à la fois. J'ai construit la **couche réseau et lots** : des modules qui traitent tous les compteurs avec les mêmes modèles, les mêmes filtres et le même validateur que l'application. L'interface, la carte, la révélation des mesures, l'évaluation E4 dans l'interface, l'export, les modèles, les données et les contrats ne sont pas mon travail.

---

## 10/11/2026 - Copie locale du dépôt

- **Travail réalisé :** clone du dépôt, puis passage sur la branche `Team5-eval` (commit `9b5a6b8`, d'après le reflog local).
- **Résultat :** simple copie locale. Aucune contribution E5 n'est prouvée ce jour-là.
- **Entre le 10/11 et le 24/11 :** je n'ai retrouvé aucune trace d'activité. Cela ne prouve pas qu'il n'y en a pas eu. *À compléter.*

## 24/11/2026 (matin) - Périmètre, point d'entrée unique et routage v0.1

- **Objectif :** choisir un périmètre qui n'empiète pas sur le travail des autres, puis offrir un seul point d'entrée pour toutes les méthodes de prévision E2 et E3.
- **Travail réalisé et outils utilisés** (Git, uv, pytest, ruff, Claude Code) :
  - 10:33-10:47 : inspection des branches, création locale de `Team5-fiabilité` et avance rapide jusqu'à `73478fd`, alignée sur `dev` ; simulation de fusion sans conflit ; rien n'est poussé. Mon rôle est d'abord noté « Reliability, Export and Testing », puis fixé à 10:40 sur « application et passage à l'échelle ». Un message pour l'équipe a été rédigé, sans preuve d'envoi.
  - 10:48 : `service.py` (renommé plus tard [`orchestration.py`](../../src/app/orchestration.py)) avec la fonction `request_forecast(case, method_name, history)`. Elle vérifie que la méthode existe, convient au type de compteur et est installée, ne garde que les données publiées avant la prévision, lance le calcul puis fait valider les 24 heures prévues par le validateur V1. Un échec devient un résultat `unavailable` ou `error`.
  - Catalogue de départ : `e2-weekly-naive` et `e2-weekly-profile-median` (disponibles) ; `e2-mlp` (pas encore branché à `predict_24h`) ; `e3-chronos2-frozen` (paquet `chronos` absent, pas encore exécuté) ; `e3-chronos2-frozen-precomputed` (résultat E3 enregistré, relu) ; `e3-chronos2-adapted` et `e3-timesfm` (pas encore implémentés par E3).
  - 10:56 : [`routing.py`](../../src/app/routing.py) v0.1. Pour chaque compteur, il essaie les méthodes dans un ordre fixé et passe à la suivante en cas d'échec (repli). Une méthode est écartée avant tout calcul si elle n'est pas installée, si une donnée manque ou si l'historique est trop court. Sans résultat complet, le résultat le plus complet est renvoyé tel quel.
- **Paramètres retenus :** minimum d'historique E2 de 168 h (déclaré par E2) ; minimum E3 de 1 h (choix provisoire, E3 n'en déclare pas) ; délai de publication de 24 h (hypothèse de la configuration commune).
- **Contrôles :** tests du catalogue, des refus, des erreurs et des 24 horizons ; essai sur une vraie référence E2. Les tests ont d'abord échoué faute d'environnement, installé ensuite selon la procédure du projet.
- **Résultats :** 10 tests réussis pour le service, puis 22 avec le routage.
- **Analyse et décision :**
  - Règle pour tout le code : **une heure qu'on ne sait pas prévoir reste vide**, jamais remplacée par zéro. Un échec donne un statut et une raison, pas un plantage.
  - « Calculé à la demande » et « relu » sont distincts : un résultat E3 enregistré n'utilise pas l'historique fourni.
  - Écart au contrat : `doc/CONTRATS.md` §9 propose `predict(case_id, method_name, use_cache)` et d'autres fonctions. J'expose `request_forecast`, sans `use_cache`, et je ne couvre pas toutes ces interfaces.
  - L'ordre des méthodes est déclaré provisoire : il ne repose sur aucun score.
- **Tests :** [`test_app_orchestration.py`](../../tests/test_app_orchestration.py) (fichier nommé `test_app_service.py` à l'époque), [`test_app_routing.py`](../../tests/test_app_routing.py).
- **Prochaine étape :** rendre la couverture du réseau visible.

## 24/11/2026 (11:00) - Couverture du réseau

- **Objectif :** savoir combien de compteurs reçoivent vraiment une prévision complète de 24 heures, et pourquoi les autres n'en reçoivent pas.
- **Travail réalisé :** [`coverage.py`](../../src/app/coverage.py) suit chaque compteur étape par étape : dans l'inventaire, dans l'historique, mesuré, historique suffisant, méthode utilisable, prévision réellement produite (pandas, pytest).
- **Contrôles :** tests sur données synthétiques ; essai réel sur les 113 compteurs.
- **Résultats :** 36 tests réussis. Des effectifs décimaux ont été corrigés. Les résultats réels de cet essai n'ont pas été conservés. Tests : [`test_app_coverage.py`](../../tests/test_app_coverage.py).
- **Décision :** un compteur n'est couvert **que si la prévision existe vraiment**. Avoir une méthode « utilisable » ne suffit pas.
- **Prochaine étape :** mesurer le passage à l'échelle.

## 24/11/2026 (14:52) - Traitement par lots et mesures d'échelle (E5-SCALE-001)

- **Question :** vaut-il mieux relire le fichier de mesures `counts.csv` (414 Mo) pour chaque cas, ou le lire une seule fois pour tout le lot ?
- **Travail réalisé :** [`batch.py`](../../src/app/batch.py) (`run_batch`) traite une liste de cas ; si un cas échoue, les autres continuent, et l'ordre, le statut et la prévision de chaque cas sont conservés. [`benchmark_scale.py`](../../src/app/benchmark_scale.py) mesure le temps et la mémoire (psutil). J'ai contesté une partie du code et réduit le périmètre du benchmark en cours de route.
- **Conditions :** routage v0.1, référence `weekly_naive` d'E2, cas E4 `proto-v1`, une origine de validation, un seul ordinateur (8 cœurs, 15,8 Go), processus neuf à chaque mesure, 2 ou 3 répétitions propres.
- **Résultats** (médianes, détail dans [`E5-scalabilite-mesures.json`](../experiments/E5-scalabilite-mesures.json)) :

  | Cas | Cas par cas | Lecture unique | Gain | Mémoire (cas par cas / lot) |
  |---:|---:|---:|---:|---:|
  | 10 | 35,53 s | 8,96 s | 4,0× | 170,5 / 675 Mo |
  | 25 | 100,40 s | 9,65 s | 10,4× | 172 / 676 Mo |
  | 50 | 281,84 s | 10,78 s | 26,1× | 173,9 / 675 Mo |
  | 112 | non mesuré | 14,18 s | - | - / 674,5 Mo |

  - La lecture du fichier prend 8,19 s sur 9,70 s (84 %) lors d'une mesure détaillée à 25 cas.
  - Les deux modes donnent les mêmes prévisions : 600 lignes identiques à 25 cas.
  - 60 tests E5 ; 283 dans le dépôt (hors tests qui demandent `torch`).
- **Analyse :** le lot est jusqu'à 26 fois plus rapide, mais il utilise environ 4 fois plus de mémoire car tout l'historique est chargé. Deux mesures perturbées sont gardées mais exclues des médianes (cas par cas à 25 cas : 148,89 s ; lot à 112 cas : 19,38 s). La forte variation du cas par cas à 50 cas (199,62 à 364,05 s) reste inexpliquée ; aucune veille n'est enregistrée pendant la mesure de 364 s.
- **Décision :** lot à partir de 10 cas ; lecture par compteur pour l'usage interactif.
- **Limites :**
  - Seuil de rentabilité non établi : une seule mesure à 2 cas (7,1741 s cas par cas, 8,4398 s en lot), non répétée, notée dans le journal de session et absente des preuves déposées (I7).
  - Le détail (statuts, volumes) manque pour les mesures de lot antérieures au journal ; le manifeste ne contient pas d'empreinte de l'instantané.
  - Mesures non refaites en v0.3 ni avec HGB ou Chronos-2.
- **Preuves :** [`E5-scalabilite.md`](../experiments/E5-scalabilite.md), [journal](../experiments/E5-scalabilite-journal.jsonl), [log](../experiments/E5-scalabilite-log.txt). Tests : [`test_app_batch.py`](../../tests/test_app_batch.py), [`test_app_benchmark.py`](../../tests/test_app_benchmark.py).

## 24/11/2026 (15:27) - Relecture, contrôle de fraîcheur (v0.2) et rapport de couverture

- **Objectif :** vérifier la solidité de l'ensemble, puis produire une couverture reproductible au format du contrat.
- **Travail réalisé :**
  - J'ai demandé une relecture. Je pensais la mission terminée ; la relecture a montré que non : un compteur arrêté depuis des mois recevait une prévision « complète » fabriquée à partir de vieilles semaines.
  - Routage v0.2 : ajout d'un **contrôle de fraîcheur**. Une méthode est écartée si la dernière mesure date de plus de 168 heures.
  - [`coverage_report.py`](../../src/app/coverage_report.py) produit `coverage.csv` au format de `doc/templates/coverage.csv`, un rapport lisible et un manifeste.
- **Contrôles :** couverture réelle avant et après la règle ; colonnes et budgets vérifiés ; régénération identique.
- **Résultats :** 4 à 5 compteurs changent de statut ; 74 tests, puis 87 avec le rapport. Les fichiers déposés ont été régénérés en v0.3 (entrée suivante) ; leurs chiffres :

  | Origine (UTC) | Mesurés | Récents | Méthode éligible | Prévus 24 h / 113 | Prévus / 112 (dans l'étude) |
  |---|---:|---:|---:|---:|---:|
  | 30/06/2026 22:00 | 102 | 100 | 100 | 95 (84,1 %) | 95 (84,8 %) |
  | 31/08/2026 22:00 | 102 | 98 | 98 | 93 (82,3 %) | 93 (83,0 %) |
  | 12/11/2026 23:00 | 112 | 107 | 107 | 92 (81,4 %) | 92 (82,1 %) |

  Refus par origine (compteurs) : périmés 2 / 4 / 5 ; sans mesure locale 10 / 10 / 0 ; méthode appelée sans résultat 5 / 5 / 15 ; hors étude 1 / 1 / 1. `coverage.csv` contient 429 cas : 280 `fallback_complete`, 75 `unavailable`, 60 `data_unavailable`, 11 `stale_history`, 3 `out_of_scope`.
- **Analyse :**
  - Toutes les prévisions produites concernent des compteurs connus. Aucun nouveau compteur n'est prévu : les résultats E3 sont indexés par cas E4 et ne correspondent pas à ces origines techniques.
  - Le budget local (24, 72 ou 168 h) ne change aucun statut, car aucune méthode exécutée ne l'utilise.
  - Ce sont des origines techniques, pas des cas E4. Les deux dernières sont après la validation : elles décrivent la disponibilité, sans score.
- **Décision :** seuil de fraîcheur de 168 h, **provisoire et non validé scientifiquement**. J'ajoute des statuts absents du contrat (`out_of_scope`, `stale_history`, `unavailable`, `no_available_method`) sans modifier le contrat : leur adoption reste à proposer à E4.
- **Preuves :** [`E5-couverture.md`](../experiments/E5-couverture.md), [`E5-couverture/`](../experiments/E5-couverture/). Tests : [`test_app_coverage_report.py`](../../tests/test_app_coverage_report.py).
- **Prochaine étape :** justifier l'ordre des deux références E2.

## 24/11/2026 (15:53 et 18:22) - Comparaison de deux méthodes (E5-SELECT-001) et routage v0.3

- **Question :** quelle référence E2 placer en premier : la même heure la semaine précédente (`weekly_naive`) ou la médiane des quatre dernières semaines ?
- **Protocole :** [`method_selection.py`](../../src/app/method_selection.py) applique les deux méthodes aux **mêmes 6 014 cas** E4 de validation (juillet-août 2026, sites connus, empreintes contrôlées, aucun cas de test). Règle fixée **avant** le calcul : la médiane n'est choisie que si la différence de MAE et la borne haute de son intervalle de confiance à 95 % sont négatives. Ajout, avant calcul, du retrait des 203 513 lignes postérieures à la validation. Essai à blanc sur les 6 014 cas.
- **Incident de procédure :** à 15:58, le calcul réel a été lancé par Claude Code avant que j'aie validé les garde-fous. Je l'ai fait arrêter à 16:01, vers 500 cas, sans score ni fichier produit. J'ai exigé une nouvelle validation avant de relancer. 109 tests E5 à ce stade (332 dans le dépôt, hors `torch`).
- **Résultats** (18:22, [`scores.csv`](../experiments/E5-selection/scores.csv)) :

  | Méthode | MAE macro | RMSE | Biais | Cas avec repli |
  |---|---:|---:|---:|---:|
  | Semaine précédente | 29,75 | 53,67 | +2,15 | 628 |
  | Médiane 4 semaines | **27,01** | **47,02** | +8,15 | 204 |

  Différence : **−2,73 vélos/h, IC 95 % [−3,22 ; −2,29]** (bootstrap apparié), sur 95 compteurs évaluables parmi 97 et 133 624 heures. La médiane gagne sur 91 compteurs sur 95. Conclusion inchangée sans les cas périmés (5 758 cas). Agrégats recalculés de façon indépendante.
- **Analyse :** la médiane est meilleure en moyenne, mais elle **surestime** (biais environ 4 fois plus fort) et perd sur 4 compteurs et aux horizons 9 et 10. Un seul été ; score calculé par le code V1, pas par E4. Le routage était en v0.2 pendant le calcul, sans effet : chaque méthode était appelée seule.
- **Décision :** routage v0.3 (18:54), avec la médiane avant la semaine précédente. 116 tests E5 (339 dans le dépôt).
- **Limites :** la règle v0.3 n'a **pas été testée sur des cas indépendants**, comme le demande le sujet. La durée de la couverture régénérée (2 373 s) est inutilisable : Windows s'est mis en veille de 18:57:46 à 19:36:24, soit environ 2 318 s (I4).
- **Preuves :** [`E5-SELECT-001.md`](../experiments/E5-SELECT-001.md), [`E5-selection/`](../experiments/E5-selection/). Tests : [`test_app_method_selection.py`](../../tests/test_app_method_selection.py).

## 24/11/2026 (19:47) - Parcours complet sur sept scénarios (E5-PARCOURS-001)

- **Objectif :** montrer tout le chemin d'une prévision : compteur, historique, contrôle des données, couverture, routage, calcul, vérification et explication. Le parcours s'arrête avant la révélation des mesures et le score.
- **Travail réalisé :** [`workflow.py`](../../src/app/workflow.py), en ligne de commande, et sept scénarios réels R1 à R7, tous en validation, choisis pour illustrer les cas (ils ne sont pas représentatifs du réseau).
- **Résultats** (132 tests E5, 355 dans le dépôt) :

  | Scénario | Statut | Remarque |
  |---|---|---|
  | R1 compteur connu récent | `fallback_complete` | médiane E2 calculée ; MLP non branché |
  | R2 compteur connu périmé | `stale_history` | dernière mesure il y a 3 119 h |
  | R3 nouveau compteur, cas E4 | `fallback_complete` | résultat E3 relu, non recalculé (`saved_result_read_not_recalculated`) |
  | R4 erreur E3 enregistrée | `data_unavailable` | routage seul : `error` (I1) |
  | R5 nouveau compteur sans donnée | `data_unavailable` | routage seul : `unavailable` (I1) |
  | R6 méthode indisponible | `unavailable` | message trompeur (I2) |
  | R7 hors étude | `out_of_scope` | exclusion visible |

- **Problèmes trouvés :**
  - I1 : pour R4 et R5, la couverture refuse le cas, alors que le routage seul, utilisé par `batch`, appelle le résultat E3 enregistré et renvoie `error` ou `unavailable`. Cause : pour un résultat relu, les contrôles d'historique et de fraîcheur ne s'appliquent pas.
  - I2 : R6 affiche « aucune méthode éligible » et `no_method_executed`, alors qu'une méthode éligible a été essayée.
- **Décision :** documenter I1 et I2 sans les corriger pour l'instant.
- **Preuves :** [`E5-workflow-demo.md`](../experiments/E5-workflow-demo.md), [`E5-workflow-demo/`](../experiments/E5-workflow-demo/). Tests : [`test_app_workflow.py`](../../tests/test_app_workflow.py).

## 24/11/2026 (19:59) - Expérience de cache (E5-CACHE-001) : première exécution invalide

- **Question :** garder en mémoire un résultat déjà calculé réduit-il l'attente sans risque ?
- **Travail réalisé :** [`cache_experiment.py`](../../src/app/cache_experiment.py), prototype isolé que l'application n'appelle pas. Trois caches : C1, l'historique découpé par compteur ; C2, la prévision finale ; C3, un index des résultats E3. Périmètre approuvé à 20:01. Règle fixée avant : avec cache, au plus 50 % du temps sans cache, exactement les mêmes résultats, et des tests d'invalidation réussis.
- **Résultat :** 151 tests E5 (374 dans le dépôt). L'exécution est **invalide** : arrêtée avant les contrôles et toute mesure, avec une construction de C2 à 7 248 s. Le journal Windows indique une veille de 20:06:03 à 22:06:40.
- **Décision :** aucune conclusion tirée. Les fichiers sont gardés dans [`E5-cache/`](../experiments/E5-cache/) comme trace.

## 25/11/2026 - Relance du cache et audit de l'état du travail

- **Objectif :** obtenir une mesure de cache valide, puis documenter l'état du travail sans le surestimer.
- **Travail réalisé (cache) :** corrections approuvées avant la relance : empreinte des résultats E3 et des modèles ajoutée à la clé de C2, garde-fou de durée renforcé, chemin personnel masqué dans le manifeste de la première exécution. Un premier lancement a échoué avant de démarrer ; la relance unique (14:19) a fait 43 exécutions en 140 s, sans veille enregistrée.
- **Résultats** ([`E5-cache-rerun/summary.json`](../experiments/E5-cache-rerun/summary.json)) :

  | Cache | Sans cache | Avec cache | Temps restant |
  |---|---:|---:|---:|
  | C1, un compteur | 3,497 s | 0,0025 s | 0,07 % |
  | C2, même cas | 0,121 s | 0,0116 s | 9,6 % |
  | C1, 25 cas | 9,313 s | 1,788 s | 19,2 % |
  | C2, 25 cas | 9,313 s | 0,248 s | 2,7 % |
  | C3, 15 cas | 0,925 s | 0,095 s | 10,3 % |

  - Construction et disque : C1 8,29 s et 110,1 Mo ; C2 2,67 s pour 25 entrées (calcul compris) et 0,1 Mo ; C3 0,19 s et 2,6 Mo.
  - Résultats identiques avec et sans cache : prévision du scénario à un compteur, 25 cas sur 25, 15 cas sur 15.
- **Analyse et décision :** les trois caches respectent la règle, mais **je ne les intègre pas** :
  - C2 ne voit pas un changement du code E2/E3 et pourrait servir une prévision périmée ; `context_version` valait `None`.
  - L'empreinte de l'instantané est lue dans un fichier, pas recalculée. Vérifier `counts.csv` (414 Mo) à chaque requête n'est pas chronométré et pourrait annuler le gain.
  - Le seuil de rentabilité « 0 » de C2 vient d'une valeur bornée à zéro : il ne veut rien dire (I9).
  - Le cache disque de Windows n'est pas vidé ; une machine, une origine, 25 cas.

  Un outil plus rapide n'est pas meilleur s'il peut renvoyer un résultat périmé.
- **Audit (14:27) :** rédaction d'un rapport technique, depuis fusionné dans ce journal. État constaté au 25/11 :
  - `v1_app.py` n'importait que `v1_service` ; `streamlit_app.py` et `export.py` étaient encore des gabarits. Mon parcours n'était donc **pas accessible depuis l'interface**.
  - Agrégats et intervalles recalculés depuis les fichiers conservés ; les prévisions de sélection, la couverture, le parcours et les mesures d'échelle n'ont pas été relancés.
  - Les références locales de `Team2`, `Team3`, `Team4` et `Team5-fiabilité` différaient du dépôt distant ; l'empreinte des cas E4 utilisés correspond, mais leurs versions plus récentes n'ont pas été examinées.
  - 156 tests E5 réussis ; 379 dans le dépôt, hors `test_known_neural.py` et `test_known_neural_fit.py` (non chargeables sans `torch`). 11 incohérences consignées (voir « Incohérences et limites »).
- **Preuves :** [`E5-CACHE-001.md`](../experiments/E5-CACHE-001.md). Tests : [`test_app_cache_experiment.py`](../../tests/test_app_cache_experiment.py).
- **Prochaine étape :** attendre que l'application de l'équipe soit terminée pour y brancher mon travail, sans modifier les fichiers des autres d'ici là.

## 28/11/2026 - Intégration à l'application de l'équipe (`dev`)

- **Objectif :** brancher la couche réseau et lots sur l'application terminée, **sans modifier aucun fichier d'un autre membre**.
- **Travail réalisé :** examen de `dev` en lecture seule (`18788a3`, 216 commits depuis `73478fd`), puis nouvelle branche `Team5-elie-passage-echelle` créée depuis `dev`. Le travail de `Team5-fiabilité` (Rachad), non fusionné dans `dev`, n'est pas intégré. Installation du groupe `dl` (`uv sync --locked --group dev --group dl`), car `dev` importe PyTorch au chargement des modèles E3 ; instantané E1 extrait à la racine (`livraison/hist-20261117.zip`, comme `./run.sh demo`). Difficultés rencontrées :
  - **Deux `service.py`.** L'équipe avait son propre `service.py` (Sandra Oubakouk, Emmanuelle Nguyen). J'ai renommé le mien en `orchestration.py` et l'ai branché sur leurs fonctions (`published_history`, `validate_forecast`, `archived_forecasts`, `MLP_MODEL_IDS`) sans toucher leur fichier.
  - **Une vraie erreur corrigée.** Mon code lisait les résultats E3 dans l'ordre des fichiers. Avec les 7 fichiers présents sur `dev`, un cas « Chronos-2 gelé » aurait reçu « adapté v1 ». Chaque résultat est maintenant choisi par son `method_run_id`.
  - **Changements chez E2.** `MIN_HISTORY_HOURS` avait été retiré de `baseline.py` (`857ef58`) : le minimum vient maintenant de `baseline.SEASONAL_LAG` (168 h). HGB et MLP plantaient sans `context.csv` : la méthode est désormais écartée avant calcul (`input_missing:context.csv:<instantané>`).
  - **Catalogue mis à jour :** `e2-hgb`, `e2-mlp-a`, `e2-mlp-b`, Chronos-2 adapté (calculé ou relu), TimesFM relu.
- **Routage v0.4 (provisoire, non validé par E4) :** compteurs connus : HGB → médiane 4 semaines → semaine précédente (HGB est le choix par défaut d'E2 et de l'interface). Nouveaux compteurs : Chronos-2 adapté v2 → gelé → mêmes méthodes relues (choix d'E3). Les MLP et TimesFM restent au catalogue, hors chaîne par défaut. La justification est consignée dans le code (`ROUTING_EVIDENCE`), toujours sans score E4.
- **Couverture visible :** [`coverage_app.py`](../../src/app/coverage_app.py), application Streamlit séparée (entonnoir, statut par scénario, carte, raisons de refus, détail par compteur, provenance). Je ne l'ai pas ajoutée à l'interface principale, qui n'est pas la mienne. Tests : [`test_app_coverage_app.py`](../../tests/test_app_coverage_app.py) (rendu sans exception avec `streamlit.testing`).
- **Contrôles :**
  - [`test_app_integration_dev.py`](../../tests/test_app_integration_dev.py), sur données réelles : mes modules donnent **les mêmes prévisions que l'interface**. Identiques pour HGB, MLP A et les résultats E3 relus (adapté et gelé) ; égales à 1e-6 près pour Chronos-2 calculé sur le moment. Deux méthodes relues pour un même cas reçoivent chacune leur `method_run_id`. Ces tests ne tournent que si les données sont installées.
  - Aucune mesure publiée après `origine − 24 h` n'est transmise à E2.
  - Le compteur « 39 quai François Mauriac NO-SE », arrêté depuis début juillet et signalé dans `src/app/README.md` §8, est refusé au 31/08 par le contrôle de fraîcheur. La valeur de 1 320 h a été relevée pendant l'intégration et n'est pas conservée dans les preuves ; `E5-couverture-dev/coverage.csv` donne 1 344 h, car son origine est décalée d'un jour. La fonction `service.calculate_hgb` de l'interface, appelée directement, produisait quand même 24 heures pour ce cas, mais l'interface désactive cette date ; je ne l'ai pas revérifié depuis.
- **Résultats :**
  - Suite complète du dépôt : **740 réussis, 0 échec, 1 ignoré**. Ruff sans erreur sur mes fichiers.
  - Couverture refaite ([`E5-couverture-dev.md`](../experiments/E5-couverture-dev.md), budget 168 h, 113 compteurs) :

    | Origine | Complets avant (v0.3) | Complets après (v0.4) | dont nouveaux compteurs |
    |---|---:|---:|---:|
    | 30/06/2026 | 95 | **100** | 0 → 5 |
    | 31/08/2026 | 93 | **98** | 0 → 5 |
    | 12/11/2026 | 92 | **107** | 0 → 15 |

  - Sur les 429 cas : les 75 cas `unavailable` deviennent complets avec Chronos-2 adapté v2 ; les 280 cas de compteurs connus passent du repli (médiane) à HGB complet. Inchangés : 60 `data_unavailable`, 11 `stale_history` (5 compteurs sur 3 sites, dernière mesure il y a 404 à 6 360 h), 3 hors étude. Durée : 235,4 s.
  - Parcours refait ([`E5-workflow-demo-dev.md`](../experiments/E5-workflow-demo-dev.md)) : R1 → HGB complet ; R2 → refus `stale_history` ; R3 et R6 → Chronos-2 adapté calculé ; R4 et R5 → `data_unavailable` ; R7 → hors étude. Les situations « résultat relu » et « méthode indisponible » ne se produisent plus sur ces cas ; elles restent couvertes par des tests synthétiques.
- **Analyse :**
  - Le gain sur les nouveaux compteurs vient surtout du **branchement** de Chronos-2 adapté v2 et de l'installation de `dl`, pas d'un nouveau modèle.
  - I3 (MLP non branché) est résolu ; I1 est toujours présent ; I2 ne se produit plus avec `dl`.
  - Je n'ai pas vérifié l'absence de veille pendant les 235,4 s : I4 n'est pas formellement clos.
  - L'origine du 12/11 (heures prévues le 13/11) tombe dans la période de test final (01/10-14/11/2026, `config/project.yaml`) pour tous les compteurs. Ces prévisions, dont celles des 10 sites `S_test_new`, ont été produites sans révéler les mesures ni calculer de score.
  - Chemin personnel Windows masqué dans `E5-selection/manifest.json` avant publication (I8).
- **Non refaits :** E5-SELECT-001, E5-CACHE-001 et les mesures d'échelle restent ceux de l'état initial (`73478fd`).
- **Prochaine étape :** relire, committer et proposer le travail à l'équipe.

## 28-29/11/2026 - Publication et documentation

- **Travail réalisé :**
  - Commit `9d57b00` (28/11, 23:09) : 70 fichiers, tous nouveaux (10 modules, 11 fichiers de tests, preuves `E5-*`, rapport technique, journal, présentation). Aucun fichier existant modifié ni supprimé.
  - [Pull Request #73](https://github.com/SandraOub20/ParisPulse/pull/73) vers `dev`, ouverte le 28/11.
  - Commit `002972d` (29/11) : bilan `elie-chahoud-bilan-E5.md`. Commits `e19e7c0` et `d6a64d7` (29/11) : réécritures de ce journal.
  - Commit `951d9ae` (29/11) : journal réécrit dans l'ordre chronologique ; présentation `elie-chahoud-README.md` et bilan supprimés, leur contenu étant repris ici. La PR #76 (branche `Team5-elie-journal`), qui ajoutait une ancienne copie du journal sous le nom `elie-chahoud-README.md`, a été fermée sans fusion.
  - Commit `9af1e1d` (29/11) : fusion du rapport technique `E5-application-passage-echelle-rapport-final.md` dans ce journal, devenu mon seul document individuel, et suppression du rapport séparé.
- **Contrôles (29/11) :** comptage des 171 tests E5 (tableau ci-dessous) ; relance des tests E5 : 170 réussis, 1 ignoré, en 101,8 s ; Ruff (`check` et `format --check`) sans erreur sur mes 21 fichiers ; chiffres de couverture recomptés dans les CSV ; empreintes du code recalculées (identiques à celles de l'annexe).
- **Résultat :** le 29/11, la PR #73 est ouverte, fusionnable, sans relecture ni commentaire.
- **Prochaine étape :** obtenir une relecture de l'équipe et faire valider l'ordre des méthodes et les seuils par E4.

---

## Organisation de mon code

```text
Cas (E4 ou technique) + inventaire et historique (E1)
        |
     workflow ---> coverage ---> routing ---> orchestration ---> E2 à la demande
        |             |             ^               |-----------> E3 à la demande ou relu
   vérification  coverage_report    |               '-----------> validateur de l'interface
                                  batch <--- benchmark_scale

method_selection ---> orchestration         (expérience, chaque méthode appelée seule)
cache_experiment ---> routing, orchestration (prototype isolé)
```

| Module (`src/app/`) | Rôle | État |
|---|---|---|
| [`orchestration.py`](../../src/app/orchestration.py) | Catalogue des méthodes E2/E3 et point d'entrée `request_forecast` | Implémenté |
| [`routing.py`](../../src/app/routing.py) | Éligibilité (historique, fraîcheur, entrées), ordre et replis expliqués | Implémenté, règle provisoire |
| [`coverage.py`](../../src/app/coverage.py), [`coverage_report.py`](../../src/app/coverage_report.py) | Couverture de tout le réseau et rapport au format du contrat | Implémentés |
| [`coverage_app.py`](../../src/app/coverage_app.py) | Vue Streamlit séparée de la couverture | Implémenté |
| [`batch.py`](../../src/app/batch.py) | Traitement de nombreux cas | Implémenté |
| [`workflow.py`](../../src/app/workflow.py) | Parcours vérifié et expliqué | Implémenté, ligne de commande |
| [`benchmark_scale.py`](../../src/app/benchmark_scale.py) | Mesures de temps et de mémoire | Outil d'expérience |
| [`method_selection.py`](../../src/app/method_selection.py) | E5-SELECT-001 | Outil d'expérience |
| [`cache_experiment.py`](../../src/app/cache_experiment.py) | E5-CACHE-001 | Prototype isolé, non intégré |

`service.py` de l'interface sert **un cas à la fois** à l'utilisateur ; `orchestration`, `routing`, `coverage` et `batch` traitent **le réseau et les lots** avec les mêmes moteurs, les mêmes filtres et le même validateur.

## Tests E5

171 tests dans 11 fichiers (`tests/`). Le test ignoré est `test_real_e3_validation_accepts_coverage_case` dans `test_app_coverage.py`. Il vérifie que la validation E3 accepte un cas de couverture, puis attend l'erreur « Chronos absent ». Il s'ignore lui-même quand le paquet `chronos` est installé, pour ne pas charger le vrai modèle : c'est le cas avec le groupe `dl`, utilisé pour toutes les exécutions du 28 et du 29/11. Sans `dl`, il s'exécute.

| Fichier | Tests | Fichier | Tests |
|---|---:|---|---:|
| `test_app_orchestration.py` | 15 | `test_app_batch.py` | 13 |
| `test_app_routing.py` | 27 | `test_app_benchmark.py` | 11 |
| `test_app_coverage.py` | 21 | `test_app_method_selection.py` | 22 |
| `test_app_coverage_report.py` | 13 | `test_app_workflow.py` | 16 |
| `test_app_coverage_app.py` | 3 | `test_app_cache_experiment.py` | 24 |
| `test_app_integration_dev.py` | 6 | **Total** | **171** |

## Reproduire

Prérequis, comme pour l'application de l'équipe : `uv sync --locked --group dev --group dl` et l'instantané E1 extrait à la racine (`livraison/hist-20261117.zip`, ou `./run.sh demo`).

```powershell
# Tests E5 (dont les tests d'intégration sur données réelles)
.venv\Scripts\python.exe -m pytest -q (Get-ChildItem tests\test_app_*.py).FullName

# Vue de la couverture du réseau
uv run --locked --group dl python -m streamlit run src/app/coverage_app.py

# Couverture du réseau (environ 4 minutes sur la machine de mesure)
.venv\Scripts\python.exe -m src.app.coverage_report --snapshot-dir data/processed/hist-20261117 `
  --snapshot-id hist-20261117 --origins 2026-06-30T22:00:00+00:00 2026-08-31T22:00:00+00:00 `
  2026-11-12T23:00:00+00:00 --budgets 24 72 168 --out-dir <dossier> --report-md <fichier.md>
```

Les commandes exactes de chaque mesure sont dans son manifeste (`coverage_manifest.json` pour la couverture, `manifest.json` pour la sélection, le parcours et le cache) et dans la docstring de `benchmark_scale.py`.

## Incohérences et limites

| N° | Constat | État au 29/11 |
|---|---|---|
| I1 | R4 et R5 : la couverture refuse, le routage seul renvoie `error` ou `unavailable` | **Non corrigé**, observé sur `dev` |
| I2 | R6 : « aucune méthode éligible » alors qu'une méthode a été essayée | Ne se produit plus avec `dl` ; inchangé sans `dl` |
| I3 | Compteurs connus toujours en repli, MLP non branché | Résolu (HGB branché) |
| I4 | Couverture de 2 373 s, dont environ 2 318 s de veille | Nouvelle durée 235,4 s, absence de veille non vérifiée |
| I5 | `E5-couverture.md` dit l'ordre « pas encore fondé sur des scores » alors que v0.3 s'appuie sur E5-SELECT-001 | Fiche conservée ; v0.4 justifiée par les choix E2/E3 |
| I6 | `E5-scalabilite.md` §7-8 (aucun cache mesuré) dépassé par E5-CACHE-001 | Fiche conservée |
| I7 | Mesure unique à 2 cas, hors preuves déposées | Seuil de rentabilité non établi |
| I8 | Chemin personnel dans `E5-selection/manifest.json` | Masqué le 28/11 |
| I9 | Seuil de rentabilité de C2 à 0 | Non interprétable |
| I10 | Accord variable de « responsable » dans les fiches | Fiches conservées |
| I11 | Médiane cas par cas à 25 cas : 100,41 s dans `E5-scalabilite.md`, 100,40 s dans les mesures | Valeur des mesures reprise ici |

Autres limites :

- Ordre des méthodes, seuils (168 h, minimum E3 de 1 h) et statuts ajoutés : **provisoires**, non validés par E4 ni par le professeur. Protocole commun non validé (`validated_at: null`). Mes mesures ne sont pas des scores officiels E4.
- Le choix de méthode n'a pas été testé sur des cas indépendants, ni sur `S_test_new` après gel.
- Les manifestes n'enregistrent ni commit ni empreinte du code ; les empreintes ci-dessous décrivent l'état intégré, pas forcément celui de chaque mesure.
- Les mises en veille citées viennent du journal Windows, qui n'est pas conservé dans le dépôt.
- Aucun retour d'un partenaire sur mon travail n'est documenté.

## Suites proposées (non réalisées)

1. Faire valider le protocole, l'ordre, la fraîcheur et les statuts par E4 et le professeur.
2. Tester l'ordre des méthodes sur des cas réservés (E4).
3. Résoudre I1 avec une règle commune (E3, E4).
4. Aligner `request_forecast` sur le contrat §9 avec toutes les équipes.
5. Brancher le parcours et la couverture à l'interface principale, à la révélation et à l'export, avec les autres membres E5 et E4.
6. Mesurer le coût et la couverture de HGB et Chronos-2 en lot ; refaire les mesures d'échelle sans veille, avec les versions enregistrées.
7. Cache C2 : ajouter l'empreinte du code et la version du contexte, chronométrer le contrôle de l'instantané (E2, E3).
8. Envisager C1 pour l'usage interactif, après choix du stockage et de l'invalidation (E1).

## Activités transversales

- Réutilisation du travail des autres sans le modifier : données, inventaire, instantané et rôles de sites E1 (`hist-20261117`) ; références, HGB, MLP et chargeur d'historique d'E2 ; Chronos-2 gelé et adapté et ses résultats enregistrés d'E3 ; cas, manifeste et cadre d'évaluation `proto-v1` d'E4 ; interface et `service.py` (Sandra Oubakouk, Emmanuelle Nguyen), base V1 `v1_app.py` et `v1_service.py` (commit de Sandra Oubakouk), évaluation E4 dans l'interface (Giovanni, Sandra Oubakouk), guide `src/app/README.md` (plusieurs auteurs), structure du dépôt (Emmanuelle Nguyen).
- Mesures faussées par les mises en veille de Windows écartées plutôt qu'interprétées (couverture de 2 373 s, I4 ; première exécution du cache).
- Ce que je retiens : fixer la règle de décision avant de mesurer ; un outil doit dire clairement quand il ne peut pas répondre ; travailler avec le code des autres sans le modifier et vérifier sur données réelles que mes résultats correspondent aux leurs.

## Travail en équipe

Au sein de l’équipe 5, les missions étaient réparties entre les membres, mais nous avons travaillé
ensemble sur la globalité du projet ParisPulse. Nous avons collaboré autour de l’intégration des
contributions, des vérifications, de la résolution des problèmes et de la finalisation de l’application.
Mon travail sur le passage à l’échelle s’appuyait sur les composants développés par les autres
membres, et nos échanges ont permis de faire avancer un projet commun, tout en conservant
les responsabilités propres à chacun.

## Annexe - Empreintes du code

SHA-256, 16 premiers caractères, état intégré du 28/11/2026, recalculées le 29/11. Au 25/11, `service.py` (devenu `orchestration.py`) avait l'empreinte `13f3a33e3cf9b921`.

| Fichier | Empreinte | Fichier | Empreinte |
|---|---|---|---|
| `orchestration.py` | `9aced95b7aeacdbd` | `batch.py` | `98f0e4d002a05c6e` |
| `routing.py` | `8a588981f4ebf900` | `benchmark_scale.py` | `d366665d12d4bdec` |
| `coverage.py` | `2f82e3a1ade96079` | `method_selection.py` | `bb4e54453f726405` |
| `coverage_report.py` | `ed308a283263923c` | `workflow.py` | `e7f0d858e461b1c7` |
| `coverage_app.py` | `61d52e9b08830915` | `cache_experiment.py` | `1b5d99480f6e0698` |
