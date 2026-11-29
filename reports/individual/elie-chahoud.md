# Journal individuel - Elie Chahoud (équipe 5, application et passage à l'échelle)

Auteur : Elie Chahoud

Date de dernière mise à jour : 29/11/2026

Format : [doc/templates/journal.md](../../doc/templates/journal.md). Entrées dans l'ordre chronologique. Branche `Team5-elie-passage-echelle`, proposée dans la [Pull Request #73](https://github.com/SandraOub20/ParisPulse/pull/73) vers `dev`. Le détail technique est dans le [rapport technique](E5-application-passage-echelle-rapport-final.md) et les fiches `reports/experiments/E5-*` ; les commandes pour tout reproduire sont dans le rapport (§13.1, §13.4, annexe B) et dans le manifeste de chaque mesure.

> **Journal reconstruit après coup.** Je n'ai pas tenu ce journal au jour le jour. Je l'ai reconstruit à partir du 25/11/2026 avec l'historique Git, les journaux de session et les fichiers de résultats. Les heures indiquées sont celles des événements enregistrés : elles ne mesurent pas mon temps de travail. Les nombres de tests donnés à chaque étape viennent des journaux de session (hors dépôt) ; seul le total final de 171 tests a été recompté le 29/11.
>
> **Utilisation de Claude Code.** J'ai fixé le périmètre, donné les consignes, relu et parfois contesté les résultats, et validé chaque expérience avant son lancement. Claude Code m'a aidé à écrire le code et les tests, à lancer les mesures, à analyser les résultats et à rédiger. Je ne prétends pas avoir écrit chaque ligne moi-même.

**Ma part dans l'équipe 5.** Le sujet demande : « Comment transformer cette étude en outil utilisable sur le réseau ? » (parcours complet, orchestration des calculs, couverture visible, choix justifiés). L'application Streamlit de l'équipe traite un compteur et une date à la fois. J'ai construit la **couche réseau et lots** : des modules qui traitent tous les compteurs avec les mêmes modèles, les mêmes filtres et le même validateur que l'application. L'interface, la carte, l'évaluation E4 dans l'interface, l'export, les modèles et les données ne sont pas mon travail.

---

## 10/11/2026 - Copie locale du dépôt

- **Travail réalisé :** clone du dépôt, puis passage sur la branche `Team5-eval` (commit `9b5a6b8`, d'après le reflog local).
- **Résultat :** simple copie locale. Aucune contribution E5 n'est prouvée ce jour-là.
- **Entre le 10/11 et le 24/11 :** je n'ai retrouvé aucune trace d'activité. Cela ne prouve pas qu'il n'y en a pas eu. *À compléter.*

## 24/11/2026 (matin) - Périmètre, point d'entrée unique et routage v0.1

- **Objectif :** choisir un périmètre qui n'empiète pas sur le travail des autres, puis offrir un seul point d'entrée pour toutes les méthodes de prévision E2 et E3.
- **Travail réalisé et outils utilisés** (Git, uv, pytest, ruff, Claude Code) :
  - 10:33-10:47 : inspection des branches, création locale de `Team5-fiabilité` et avance rapide jusqu'à `73478fd`, alignée sur `dev` ; simulation de fusion sans conflit ; rien n'est poussé. Mon rôle est d'abord noté « Reliability, Export and Testing », puis fixé à 10:40 sur « application et passage à l'échelle ». Un message pour l'équipe a été rédigé, sans preuve d'envoi.
  - 10:48 : `service.py` (renommé plus tard [`orchestration.py`](../../src/app/orchestration.py)) avec la fonction `request_forecast`. Elle vérifie que la méthode existe, convient au type de compteur et est installée, ne garde que les données publiées avant la prévision, lance le calcul puis contrôle les 24 heures prévues.
  - 10:56 : [`routing.py`](../../src/app/routing.py) v0.1. Pour chaque compteur, il essaie les méthodes dans un ordre fixé et passe à la suivante en cas d'échec (repli). Une méthode est écartée avant tout calcul si elle n'est pas installée, si une donnée manque ou si l'historique est trop court (168 h minimum pour E2).
- **Contrôles :** tests du catalogue, des refus, des erreurs et des 24 horizons ; essai sur une vraie référence E2. Les tests ont d'abord échoué faute d'environnement, installé ensuite selon la procédure du projet.
- **Résultats :** 10 tests réussis pour le service, puis 22 avec le routage.
- **Décision :** une règle pour tout le code : **une heure qu'on ne sait pas prévoir reste vide**, jamais remplacée par zéro. Un échec donne un statut et une raison, pas un plantage. L'ordre des méthodes est déclaré provisoire : il ne repose sur aucun score.
- **Tests :** [`test_app_orchestration.py`](../../tests/test_app_orchestration.py) (fichier nommé `test_app_service.py` à l'époque), [`test_app_routing.py`](../../tests/test_app_routing.py).
- **Prochaine étape :** rendre la couverture du réseau visible.

## 24/11/2026 (11:00) - Couverture du réseau

- **Objectif :** savoir combien de compteurs reçoivent vraiment une prévision complète de 24 heures, et pourquoi les autres n'en reçoivent pas.
- **Travail réalisé :** [`coverage.py`](../../src/app/coverage.py) suit chaque compteur étape par étape : dans l'inventaire, dans l'historique, mesuré, historique suffisant, méthode utilisable, prévision réellement produite (pandas, pytest).
- **Contrôles :** tests sur données synthétiques ; essai réel sur les 113 compteurs de `hist-20261117`.
- **Résultats :** 36 tests réussis. Des effectifs décimaux ont été corrigés. Les résultats réels de cet essai n'ont pas été conservés. Tests : [`test_app_coverage.py`](../../tests/test_app_coverage.py).
- **Décision :** un compteur n'est couvert **que si la prévision existe vraiment**. Avoir une méthode « utilisable » ne suffit pas.
- **Prochaine étape :** mesurer le passage à l'échelle.

## 24/11/2026 (14:52) - Traitement par lots et mesures d'échelle (E5-SCALE-001)

- **Question :** vaut-il mieux relire le fichier de mesures `counts.csv` (414 Mo) pour chaque cas, ou le lire une seule fois pour tout le lot ?
- **Travail réalisé :** [`batch.py`](../../src/app/batch.py) traite une liste de cas ; si un cas échoue, les autres continuent. [`benchmark_scale.py`](../../src/app/benchmark_scale.py) mesure le temps et la mémoire (psutil). J'ai contesté une partie du code et réduit le périmètre du benchmark en cours de route.
- **Conditions :** routage v0.1, référence `weekly_naive` d'E2, cas E4 `proto-v1`, une origine de validation, un seul ordinateur (8 cœurs, 15,8 Go), processus neuf à chaque mesure, 2 ou 3 répétitions.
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
- **Analyse :** le lot est jusqu'à 26 fois plus rapide, mais il utilise environ 4 fois plus de mémoire car tout l'historique est chargé. Deux mesures perturbées sont gardées mais exclues des médianes (cas par cas à 25 cas : 148,89 s ; lot à 112 cas : 19,38 s). La forte variation du cas par cas à 50 cas (199,62 à 364,05 s) reste inexpliquée.
- **Décision :** lot à partir de 10 cas ; lecture par compteur pour l'usage interactif.
- **Limites :** le seuil de rentabilité n'est pas établi (une seule mesure à 2 cas, non répétée, absente des preuves déposées). Mesures non refaites avec HGB ni Chronos-2.
- **Preuves :** [`E5-scalabilite.md`](../experiments/E5-scalabilite.md), [journal](../experiments/E5-scalabilite-journal.jsonl), [log](../experiments/E5-scalabilite-log.txt). Tests : [`test_app_batch.py`](../../tests/test_app_batch.py), [`test_app_benchmark.py`](../../tests/test_app_benchmark.py).

## 24/11/2026 (15:27) - Relecture, contrôle de fraîcheur (v0.2) et rapport de couverture

- **Objectif :** vérifier la solidité de l'ensemble, puis produire une couverture reproductible au format du contrat.
- **Travail réalisé :**
  - J'ai demandé une relecture. Je pensais la mission terminée ; la relecture a montré que non : un compteur arrêté depuis des mois recevait une prévision « complète » fabriquée à partir de vieilles semaines.
  - Routage v0.2 : ajout d'un **contrôle de fraîcheur**. Une méthode est écartée si la dernière mesure date de plus de 168 heures.
  - [`coverage_report.py`](../../src/app/coverage_report.py) produit `coverage.csv` au format de `doc/templates/coverage.csv`, un rapport lisible et un manifeste.
- **Contrôles :** couverture réelle avant et après la règle ; colonnes et budgets vérifiés ; régénération identique.
- **Résultats :** 4 à 5 compteurs changent de statut ; 74 tests, puis 87 avec le rapport ; 429 lignes dans `coverage.csv`. Le budget local (24, 72 ou 168 h) ne change aucun statut, car aucune méthode exécutée ne l'utilise.
- **Décision :** seuil de fraîcheur de 168 h, **provisoire et non validé scientifiquement**. J'ajoute des statuts absents du contrat (`out_of_scope`, `stale_history`, `unavailable`, `no_available_method`) sans modifier le contrat : leur adoption reste à proposer à E4.
- **Preuves :** [`E5-couverture.md`](../experiments/E5-couverture.md), [`E5-couverture/`](../experiments/E5-couverture/) (régénérés ensuite en v0.3). Tests : [`test_app_coverage_report.py`](../../tests/test_app_coverage_report.py).
- **Prochaine étape :** justifier l'ordre des deux références E2.

## 24/11/2026 (15:53 et 18:22) - Comparaison de deux méthodes (E5-SELECT-001) et routage v0.3

- **Question :** quelle référence E2 placer en premier : la même heure la semaine précédente (`weekly_naive`) ou la médiane des quatre dernières semaines ?
- **Protocole :** [`method_selection.py`](../../src/app/method_selection.py) applique les deux méthodes aux **mêmes 6 014 cas** E4 de validation (juillet-août 2026, sites connus). Règle fixée **avant** le calcul : la médiane n'est choisie que si la différence de MAE et la borne haute de son intervalle de confiance à 95 % sont négatives. Les 203 513 lignes postérieures à la validation sont retirées avant calcul.
- **Incident de procédure :** à 15:58, le calcul réel a été lancé par Claude Code avant que j'aie validé les garde-fous. Je l'ai fait arrêter à 16:01, vers 500 cas, sans score ni fichier produit. J'ai exigé une nouvelle validation avant de relancer. 109 tests E5 à ce stade (332 dans le dépôt, hors `torch`).
- **Résultats** (18:22, [`scores.csv`](../experiments/E5-selection/scores.csv)) :

  | Méthode | MAE macro | RMSE | Biais |
  |---|---:|---:|---:|
  | Semaine précédente | 29,75 | 53,67 | +2,15 |
  | Médiane 4 semaines | **27,01** | **47,02** | +8,15 |

  Différence : **−2,73 vélos/h, IC 95 % [−3,22 ; −2,29]**, sur 95 compteurs évaluables et 133 624 heures. La médiane gagne sur 91 compteurs sur 95. Conclusion inchangée sans les cas périmés (5 758 cas). Agrégats recalculés de façon indépendante.
- **Analyse :** la médiane est meilleure en moyenne, mais elle **surestime** (biais environ 4 fois plus fort) et perd aux horizons 9 et 10. Un seul été ; score calculé par le code V1, pas par E4.
- **Décision :** routage v0.3 (18:54), avec la médiane avant la semaine précédente. 116 tests E5 (339 dans le dépôt).
- **Limites :** la règle v0.3 n'a **pas été testée sur des cas indépendants**, comme le demande le sujet. La durée de la nouvelle couverture (2 373 s) est inutilisable : Windows s'est mis en veille de 18:57 à 19:36.
- **Preuves :** [`E5-SELECT-001.md`](../experiments/E5-SELECT-001.md), [`E5-selection/`](../experiments/E5-selection/). Tests : [`test_app_method_selection.py`](../../tests/test_app_method_selection.py).

## 24/11/2026 (19:47) - Parcours complet sur sept scénarios

- **Objectif :** montrer tout le chemin d'une prévision : compteur, historique, contrôle des données, couverture, routage, calcul, vérification et explication. Le parcours s'arrête avant la révélation des mesures et le score.
- **Travail réalisé :** [`workflow.py`](../../src/app/workflow.py), en ligne de commande, et sept scénarios réels R1 à R7 choisis pour illustrer les cas (ils ne sont pas représentatifs du réseau).
- **Résultats :** 132 tests E5 (355 dans le dépôt). Deux scénarios sur sept donnent une prévision : R1 avec la médiane E2 (le MLP n'était pas branché) et R3 avec un résultat E3 relu, non recalculé. Les cinq autres montrent un refus motivé.
- **Problème trouvé (I1) :** pour R4 et R5, la couverture refuse le cas (`data_unavailable`), alors que le routage seul, utilisé par `batch`, renvoie `error` ou `unavailable`. L'utilisateur n'obtient pas de prévision dans les deux cas, mais le message diffère.
- **Décision :** documenter I1 sans le corriger pour l'instant.
- **Preuves :** [`E5-workflow-demo.md`](../experiments/E5-workflow-demo.md), [`E5-workflow-demo/`](../experiments/E5-workflow-demo/). Tests : [`test_app_workflow.py`](../../tests/test_app_workflow.py).

## 24/11/2026 (19:59) - Expérience de cache (E5-CACHE-001) : première exécution invalide

- **Question :** garder en mémoire un résultat déjà calculé réduit-il l'attente sans risque ?
- **Travail réalisé :** [`cache_experiment.py`](../../src/app/cache_experiment.py), prototype isolé que l'application n'appelle pas. Trois caches : C1, l'historique découpé par compteur ; C2, la prévision finale ; C3, un index des résultats E3. Règle fixée avant : le cache doit diviser le temps au moins par deux, donner exactement les mêmes résultats et se vider quand les données changent.
- **Résultat :** 151 tests E5 (374 dans le dépôt). L'exécution est **invalide** : l'ordinateur s'est mis en veille de 20:06 à 22:06, et la construction de C2 affiche 7 248 s. Aucune mesure exploitable.
- **Décision :** aucune conclusion tirée. Les fichiers sont gardés dans [`E5-cache/`](../experiments/E5-cache/) comme trace.

## 25/11/2026 - Relance du cache et rapport technique

- **Objectif :** obtenir une mesure de cache valide, puis documenter l'état du travail sans le surestimer.
- **Travail réalisé :** corrections approuvées avant la relance (empreinte des résultats E3 et des modèles dans la clé de C2, garde-fou de durée, chemin personnel masqué). Un premier lancement a échoué avant de démarrer ; la relance unique (14:19) a fait 43 exécutions en 140 s, sans veille enregistrée.
- **Résultats** ([`E5-cache-rerun/summary.json`](../experiments/E5-cache-rerun/summary.json)) :

  | Cache | Sans cache | Avec cache | Temps restant |
  |---|---:|---:|---:|
  | C1, un compteur | 3,497 s | 0,0025 s | 0,07 % |
  | C2, même cas | 0,121 s | 0,0116 s | 9,6 % |
  | C1, 25 cas | 9,313 s | 1,788 s | 19,2 % |
  | C2, 25 cas | 9,313 s | 0,248 s | 2,7 % |
  | C3, 15 cas | 0,925 s | 0,095 s | 10,3 % |

  Résultats identiques avec et sans cache dans tous les cas vérifiés. C1 occupe 110,1 Mo sur le disque. 156 tests E5 réussis.
- **Analyse et décision :** les trois caches respectent la règle, mais **je ne les intègre pas**. C2 ne voit pas un changement du code E2/E3 et pourrait servir une prévision périmée. Vérifier à chaque requête que `counts.csv` n'a pas changé n'est pas chronométré et pourrait annuler le gain. Une seule machine, une origine, 25 cas. Un outil plus rapide n'est pas meilleur s'il peut renvoyer un résultat périmé.
- **Rapport technique (14:27) :** [`E5-application-passage-echelle-rapport-final.md`](E5-application-passage-echelle-rapport-final.md). Les agrégats ont été recalculés depuis les fichiers et comparés aux chiffres annoncés. 11 incohérences (I1 à I11) y sont listées. 379 tests réussis dans le dépôt, hors tests `torch`.
- **Preuves :** [`E5-CACHE-001.md`](../experiments/E5-CACHE-001.md). Tests : [`test_app_cache_experiment.py`](../../tests/test_app_cache_experiment.py).
- **Prochaine étape :** attendre que l'application de l'équipe soit terminée pour y brancher mon travail.

## 28/11/2026 - Intégration à l'application de l'équipe (`dev`)

- **Objectif :** brancher la couche réseau et lots sur l'application terminée, **sans modifier aucun fichier d'un autre membre**.
- **Travail réalisé :** examen de `dev` en lecture seule (`18788a3`, 216 commits depuis `73478fd`), puis nouvelle branche `Team5-elie-passage-echelle` créée depuis `dev`. Le travail de `Team5-fiabilité`, non fusionné dans `dev`, n'est pas intégré. Installation du groupe de dépendances `dl` (PyTorch). Difficultés rencontrées :
  - **Deux `service.py`.** L'équipe avait son propre `service.py` (Sandra Oubakouk, Emmanuelle Nguyen). J'ai renommé le mien en `orchestration.py` et l'ai branché sur leurs fonctions (`published_history`, `validate_forecast`, `archived_forecasts`, `MLP_MODEL_IDS`) sans toucher leur fichier.
  - **Une vraie erreur corrigée.** Mon code lisait les résultats E3 dans l'ordre des fichiers. Avec les 7 fichiers présents sur `dev`, un cas « Chronos-2 gelé » aurait reçu « adapté v1 ». Chaque résultat est maintenant choisi par son `method_run_id`.
  - **Changements chez E2.** `MIN_HISTORY_HOURS` avait été retiré de `baseline.py` (`857ef58`) : le minimum vient maintenant de `baseline.SEASONAL_LAG` (168 h). HGB et MLP plantaient sans `context.csv` : la méthode est désormais écartée avant calcul (`input_missing:context.csv`).
  - **Catalogue mis à jour :** HGB, MLP A et B, Chronos-2 adapté (calculé ou relu), TimesFM relu.
- **Routage v0.4 (provisoire) :** compteurs connus : HGB → médiane 4 semaines → semaine précédente (HGB est le choix par défaut d'E2 et de l'interface). Nouveaux compteurs : Chronos-2 adapté v2 → gelé → mêmes méthodes relues (choix d'E3).
- **Couverture visible :** [`coverage_app.py`](../../src/app/coverage_app.py), application Streamlit séparée (entonnoir, carte, raisons de refus, détail par compteur). Je ne l'ai pas ajoutée à l'interface principale, qui n'est pas la mienne. Tests : [`test_app_coverage_app.py`](../../tests/test_app_coverage_app.py).
- **Contrôles :**
  - [`test_app_integration_dev.py`](../../tests/test_app_integration_dev.py), sur données réelles : mes modules donnent **les mêmes prévisions que l'interface**. Identiques pour HGB, MLP A et les résultats E3 relus ; égales à 1e-6 près pour Chronos-2 calculé sur le moment. Ces tests ne tournent que si les données sont installées.
  - Aucune mesure publiée après `origine − 24 h` n'est transmise à E2.
  - Le compteur « 39 quai François Mauriac NO-SE », arrêté depuis début juillet et signalé dans `src/app/README.md` §8, est refusé au 31/08 par le contrôle de fraîcheur. La valeur de 1 320 h vient de l'exécution d'intégration (rapport, §13.3) et n'est pas conservée dans les preuves ; `E5-couverture-dev/coverage.csv` donne 1 344 h, car son origine est décalée d'un jour. Selon le rapport, la fonction HGB de l'interface appelée directement produit quand même 24 heures pour ce cas, mais l'interface désactive cette date ; je ne l'ai pas revérifié.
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
- **Analyse :** le gain sur les nouveaux compteurs vient surtout du **branchement** de Chronos-2 adapté v2 et de l'installation de `dl`, pas d'un nouveau modèle. I3 (MLP non branché) est résolu ; I1 est toujours présent. Je n'ai pas vérifié l'absence de veille pendant les 235,4 s. L'origine du 12/11 tombe dans la période de test final (01/10-14/11/2026) : ces prévisions ont été produites sans révéler les mesures ni calculer de score.
- **Non refaits :** E5-SELECT-001, E5-CACHE-001 et les mesures d'échelle restent ceux de l'état initial (`73478fd`).
- **Prochaine étape :** relire, committer et proposer le travail à l'équipe.

## 28-29/11/2026 - Publication et documentation

- **Travail réalisé :**
  - Commit `9d57b00` (28/11, 23:09) : 70 fichiers, tous nouveaux (10 modules, 11 fichiers de tests, preuves `E5-*`, rapport, journal, présentation). Aucun fichier existant modifié ni supprimé.
  - [Pull Request #73](https://github.com/SandraOub20/ParisPulse/pull/73) vers `dev`, ouverte le 28/11.
  - Commit `002972d` (29/11) : bilan `elie-chahoud-bilan-E5.md`. Commits `e19e7c0` et `d6a64d7` (29/11) : réécritures de ce journal.
- **Contrôles (29/11) :** comptage des 171 tests E5 (tableau ci-dessous) ; relance des tests E5 : 170 réussis, 1 ignoré, en 101,8 s ; Ruff (`check` et `format --check`) sans erreur sur mes 21 fichiers ; chiffres de couverture recomptés dans les CSV.
- **Résultat :** le 29/11, la PR #73 est ouverte, fusionnable, sans relecture ni commentaire.
- **Prochaine étape :** obtenir une relecture de l'équipe et faire valider l'ordre des méthodes et les seuils par E4.

---

## Tests E5

171 tests dans 11 fichiers (`tests/`). Le test ignoré est dans `test_app_coverage.py` : il ne tourne que si Chronos n'est pas installé, pour ne pas charger le vrai modèle.

| Fichier | Tests | Fichier | Tests |
|---|---:|---|---:|
| `test_app_orchestration.py` | 15 | `test_app_batch.py` | 13 |
| `test_app_routing.py` | 27 | `test_app_benchmark.py` | 11 |
| `test_app_coverage.py` | 21 | `test_app_method_selection.py` | 22 |
| `test_app_coverage_report.py` | 13 | `test_app_workflow.py` | 16 |
| `test_app_coverage_app.py` | 3 | `test_app_cache_experiment.py` | 24 |
| `test_app_integration_dev.py` | 6 | **Total** | **171** |

## Limites et points ouverts

- Ordre des méthodes, seuils (168 h) et statuts ajoutés : **provisoires**, non validés par E4 ni par le professeur. Mes mesures ne sont pas des scores officiels E4.
- I1 non corrigé : couverture et routage seul donnent un statut différent pour R4 et R5.
- Le choix de méthode n'a pas été testé sur des cas indépendants, ni sur les nouveaux compteurs réservés au test final.
- Mesures d'échelle non refaites avec HGB et Chronos-2 ; seuil de rentabilité du lot non établi.
- Aucun retour d'un partenaire sur mon travail n'est documenté.

## Activités transversales

- Réutilisation du travail des autres sans le modifier : données et inventaire E1 (`hist-20261117`) ; références, HGB et MLP d'E2 ; Chronos-2 gelé et adapté et ses résultats enregistrés d'E3 ; cas et cadre d'évaluation `proto-v1` d'E4 ; interface et `service.py` (Sandra Oubakouk, Emmanuelle Nguyen), évaluation E4 dans l'interface (Giovanni, Sandra Oubakouk), guide `src/app/README.md` (plusieurs auteurs), structure du dépôt (Emmanuelle Nguyen).
- Mesures faussées par les mises en veille de Windows écartées plutôt qu'interprétées (couverture de 2 373 s, premier cache).
- Ce que je retiens : fixer la règle de décision avant de mesurer ; un outil doit dire clairement quand il ne peut pas répondre ; travailler avec le code des autres sans le modifier et vérifier sur données réelles que mes résultats correspondent aux leurs.
