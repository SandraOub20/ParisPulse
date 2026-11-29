# Journal individuel — Équipe 5 (E5)

**Nom :** Elie Chahoud
**Projet :** ParisPulse — Data Science
**Équipe :** E5 — Application et passage à l'échelle
**Branche personnelle :** `Team5-elie-passage-echelle` (dépôt `SandraOub20/ParisPulse`)
**Pull Request :** #73, de `Team5-elie-passage-echelle` vers `dev` — **ouverte, en attente de revue** (non fusionnée au 29/11/2026)
**Date de mise à jour :** 29/11/2026
**Objet :** bilan de mes contributions techniques (couche réseau et lots), des expériences menées, des validations et des limites

---

> **Nature de ce journal.** Ce journal a été reconstruit **rétrospectivement** à partir du
> 25/11/2026 (journaux de session, reflog Git, manifestes d'expérience et fichiers), et non
> tenu au fil du projet. Les sections 1 à 15 présentent le travail par thème ; le détail daté
> d'origine est conservé en **annexe A**.
>
> **Attribution.** J'ai défini le périmètre, donné les consignes, choisi les options, examiné
> et contesté les résultats et approuvé chaque étape expérimentale. Claude Code a assisté
> l'implémentation, les tests, l'exécution des mesures, l'analyse et la rédaction ; je ne
> prétends pas avoir écrit chaque ligne ni lancé moi-même chaque commande.
>
> **Légende employée dans tout le journal.**
>
> | Terme | Sens |
> |---|---|
> | **Implémenté** | Code présent dans ma PR, testé et appelable en Python ou en ligne de commande |
> | **Expérience** | Outil ou mesure servant à répondre à une question ; ses résultats ne sont pas des scores officiels E4 |
> | **Prototype isolé** | Code d'expérience appelé par aucun module applicatif |
> | **Provisoire** | Choix E5 appliqué, mais non validé par E4 ni par le professeur |
> | **Observation / limite** | Constat tiré des preuves, y compris ce qui n'est pas résolu |

Documents liés : rapport technique
[`E5-application-passage-echelle-rapport-final.md`](E5-application-passage-echelle-rapport-final.md),
présentation [`elie-chahoud-README.md`](elie-chahoud-README.md), bilan court
[`elie-chahoud-bilan-E5.md`](elie-chahoud-bilan-E5.md), preuves `reports/experiments/E5-*`.

---

## 1. Contexte et objectifs

Le sujet confie à l'équipe 5 la question : « Comment transformer cette étude en outil
utilisable sur le réseau ? », avec pour attendus un **parcours complet**, l'**orchestration
des calculs**, une **couverture visible** et des **choix justifiés**. Il demande aussi de
mesurer l'effet de l'extension sur l'attente et la mémoire, d'examiner le précalcul et les
caches, et de tester la règle de choix sur des cas qui n'ont pas servi à la choisir.

L'interface Streamlit de l'équipe (`src/app/streamlit_app.py`, `src/app/service.py`,
réalisée par d'autres membres) traite **un cas à la fois** pour l'utilisateur. Ma
contribution est la **couche réseau et lots** : des modules qui traitent **tous les
compteurs** avec les mêmes moteurs E2/E3, les mêmes filtres d'historique et le même
validateur que l'interface, en appelant `service.py` **sans le modifier**.

Mes objectifs personnels étaient :

- offrir un point d'entrée unique aux méthodes de prévision E2 et E3 (orchestration) ;
- choisir automatiquement une méthode selon le type de site et les données disponibles,
  avec des replis expliqués (routage) ;
- rendre visible, pour tout le réseau, quels compteurs reçoivent une prévision et pourquoi
  les autres sont refusés (couverture) ;
- traiter de nombreux cas et mesurer l'attente et la mémoire (lots et passage à l'échelle) ;
- justifier l'ordre des méthodes par une comparaison (sélection) et examiner l'intérêt
  d'un cache ;
- démontrer le parcours de bout en bout, puis intégrer le tout à l'application terminée de
  l'équipe, en le testant sur données réelles.

**Hors de mon périmètre :** l'interface principale et la carte, la révélation des
observations, l'export, l'évaluation officielle E4, les modèles, les données et les
contrats partagés.

## 2. Architecture et orchestration de l'application

### 2.1 Vue d'ensemble

```text
Cas (E4 ou technique) + inventaire et historique (E1)
        |
     workflow ----> coverage ----> routing ----> orchestration ----> E2 à la demande (service.py)
        |              |              ^                |-----------> E3 à la demande / archivé
   vérification   coverage_report     |                '-----------> validateur (service.validate_forecast)
                  coverage_app      batch <---- benchmark_scale

method_selection ---> orchestration          (expérience)
cache_experiment ---> routing, orchestration (prototype isolé)
```

| Module (`src/app/`) | Lignes | Rôle | État |
|---|---:|---|---|
| `orchestration.py` | 584 | Catalogue des méthodes E2/E3 et point d'entrée `request_forecast` | Implémenté |
| `routing.py` | 447 | Éligibilité, ordre de préférence et replis | Implémenté, règle **provisoire** |
| `coverage.py` | 660 | Classement de chaque compteur par niveaux successifs | Implémenté |
| `coverage_report.py` | 487 | Rapport reproductible au format du gabarit `coverage.csv` | Implémenté (CLI) |
| `coverage_app.py` | 292 | Vue Streamlit séparée de la couverture | Implémenté |
| `batch.py` | 323 | Traitement de nombreux cas, isolation des échecs | Implémenté |
| `benchmark_scale.py` | 432 | Mesures d'attente et de mémoire | Outil d'expérience |
| `method_selection.py` | 600 | Comparaison de deux références E2 (E5-SELECT-001) | Outil d'expérience |
| `workflow.py` | 628 | Parcours complet vérifié et expliqué (CLI) | Implémenté |
| `cache_experiment.py` | 689 | Trois couches de cache (E5-CACHE-001) | Prototype isolé |

### 2.2 Le module d'orchestration

`orchestration.py` (initialement nommé `service.py`, renommé lors de l'intégration, voir §12)
contient :

- un **catalogue** de méthodes (`MethodInfo`, `list_methods`, `get_method_info`) indiquant
  l'équipe d'origine, le scénario (site connu ou nouveau site), le mode (calcul **à la
  demande** ou résultat **archivé**) et la disponibilité réelle sur la machine
  (`method_availability`, `case_inputs_available`) ;
- la fonction **`request_forecast(case, method_name, history)`** qui vérifie que la méthode
  existe, convient au scénario et est disponible, restreint l'historique à ce qui était
  publié avant la coupure (`_allowed_history`, via `service.published_history`), appelle la
  méthode (`_run_e2_live`, `_run_e3_live` ou `_run_e3_precomputed`), puis fait valider les
  24 horizons (`_validate`, via `service.validate_forecast`) ;
- **`saved_forecast`**, qui relit une prévision E3 archivée en la sélectionnant par
  `method_run_id` (et non par ordre de fichier, voir §11).

Principes appliqués : une méthode absente ou une donnée manquante produit un **statut et une
raison** (`unavailable`, `error`…) au lieu d'une exception ; **une heure non prévue reste
vide, jamais remplacée par zéro** ; un résultat archivé est étiqueté comme lu et non
recalculé.

Après intégration, le catalogue contient notamment `e2-hgb`, `e2-mlp-a`, `e2-mlp-b`
(identifiants repris de `service.MLP_MODEL_IDS`), les deux références E2
(`e2-weekly-profile-median`, `e2-weekly-naive`), Chronos-2 gelé et adapté v2 **à la
demande** et **archivés**, et TimesFM archivé.

**Tests :** `tests/test_app_orchestration.py` (catalogue, refus, erreurs, 24 horizons).

## 3. Routage des méthodes de prévision

### 3.1 Règle actuelle (v0.4, provisoire)

`routing.route_forecast(case, history)` essaie les méthodes dans l'ordre défini par
`ROUTES` et renvoie une `RoutingDecision` contenant la méthode retenue, le résultat et la
liste des étapes (`skipped`, `failed`, `selected`) avec leur raison.

| Scénario | Ordre essayé (`ROUTES`, `src/app/routing.py`) | Justification enregistrée (`ROUTING_EVIDENCE`) |
|---|---|---|
| Site connu | `e2-hgb` → `e2-weekly-profile-median` → `e2-weekly-naive` | HGB : méthode par défaut d'E2 et de l'interface ; ordre des références : E5-SELECT-001 (§6) |
| Nouveau site | `e3-chronos2-adapted` → `e3-chronos2-frozen` → `e3-chronos2-adapted-precomputed` → `e3-chronos2-frozen-precomputed` | Chronos-2 adapté v2 : version retenue par E3 |

Une méthode est **écartée avant tout calcul** si elle est indisponible, si une entrée
manque (par exemple `input_missing:context.csv:<instantané>` pour HGB/MLP), si l'historique
est insuffisant (`insufficient_history`) ou trop ancien (`stale_history`). La première
méthode éligible qui produit 24 horizons valides est retenue ; sinon la suivante est
essayée. Sans résultat complet, le résultat le plus complet est renvoyé tel quel, avec la
raison.

| Paramètre | Valeur | Statut |
|---|---|---|
| Minimum d'historique E2 | 168 h, dérivé de `baseline.SEASONAL_LAG` | déclaré par E2 |
| Minimum de support E3 | 1 h (`E3_MIN_SUPPORT_HOURS`) | provisoire E5 (E3 n'en déclare pas) |
| Fraîcheur maximale | 168 h (`MAX_HISTORY_AGE_HOURS`) | **provisoire, non validée scientifiquement** |
| Latence de publication | 24 h | reprise de la configuration commune |
| Version | `e5-routing-v0.4`, `provisional_not_validated_by_E4` | constantes du module |

### 3.2 Évolution du routage

| Version | Changement | Motif |
|---|---|---|
| v0.1 | Première chaîne avec replis | Utilisée pour les mesures d'échelle (§5) |
| v0.2 | Contrôle de **fraîcheur** (168 h) | Une revue technique a montré qu'un compteur arrêté depuis des mois recevait une prévision « complète » par repli sur des semaines anciennes ; 4 à 5 compteurs reclassés |
| v0.3 | Médiane 4 semaines **avant** valeur à J-7 | Résultat d'E5-SELECT-001 (§6) |
| v0.4 | HGB en tête des sites connus ; Chronos-2 adapté v2 (à la demande puis archivé) en tête des nouveaux sites | Intégration à `dev` : méthodes désormais branchées et choisies par E2 et E3 |

### 3.3 Comportement vérifié

- **Site connu :** `test_routing_selects_hgb_for_a_known_site`
  (`tests/test_app_integration_dev.py`) vérifie sur données réelles que HGB est retenu.
- **Compteur arrêté :** le compteur « 39 quai François Mauriac NO-SE »
  (`100036718-104036718`), signalé dans `src/app/README.md` §8, est refusé pour le
  31/08/2026 : toutes les étapes sont `skipped` avec la raison
  `stale_history:age=1320h,max=168h`, et la prévision reste vide
  (`test_stopped_counter_is_refused_with_explicit_reason`). Hors interface, la fonction
  `service.calculate_hgb` appelée directement renvoie 24 heures pour ce cas ; dans
  l'interface, cette date est désactivée par le calendrier. (Vérifié le 29/11/2026 : le cas
  de l'interface pour le 31/08 a pour origine le 30/08 22:00 UTC, d'où 1 320 h ; dans la
  couverture, dont l'origine technique est le 31/08 22:00 UTC, le même compteur apparaît à
  1 344 h.)
- **Nouveau site :** sur la couverture intégrée, les 75 cas de nouveaux sites complets sont
  servis par `e3-chronos2-adapted` (§4).
- **Tests unitaires :** `tests/test_app_routing.py` (éligibilité, fraîcheur, ordre, replis,
  indisponibilités).

## 4. Gestion de la couverture

### 4.1 Ce que j'ai implémenté

`coverage.py` classe chaque compteur inventorié, pour chaque origine (et chaque budget local
pour les nouveaux sites), par niveaux successifs :

inventorié → présent dans l'historique → au moins une mesure publiée avant la coupure →
historique suffisant → historique **récent** → au moins une méthode éligible → prévision de
24 h **réellement calculée**.

L'**éligibilité n'est jamais comptée comme une réussite** : seul le dernier niveau compte
comme couvert. Deux dénominateurs sont donnés (inventaire complet, 113 compteurs ; périmètre,
112 compteurs dotés d'un scénario) et aucun compteur n'est retiré silencieusement.

`coverage_report.py` produit, en ligne de commande, le fichier `coverage.csv` aux colonnes
exactes du gabarit `doc/templates/coverage.csv`, des fichiers de détail, de raisons et de
synthèse, un manifeste (empreintes SHA-256 de l'instantané, paramètres, durée, commande) et
un rapport Markdown généré. `coverage_app.py` affiche ces résultats dans une **application
Streamlit séparée** (entonnoir, statut par scénario, carte, raisons de refus, détail par
compteur, provenance), l'interface principale n'étant pas la mienne.

Statuts ajoutés par E5 au contrat : `out_of_scope` et `stale_history` (déclarés dans le
manifeste comme `non_contract_statuses`).

**Tests :** `tests/test_app_coverage.py`, `tests/test_app_coverage_report.py`,
`tests/test_app_coverage_app.py` (dont un rendu de la page sans exception via
`streamlit.testing`).

### 4.2 Résultats vérifiés (113 compteurs, trois origines techniques)

Preuves : `reports/experiments/E5-couverture/` (avant intégration, v0.3) et
`reports/experiments/E5-couverture-dev/` (après intégration, v0.4), recomparées le
29/11/2026 à partir de `coverage_details.csv`.

| Origine (UTC) | Complets avant (v0.3) | Complets après (v0.4) | dont nouveaux sites (avant → après) |
|---|---:|---:|---:|
| 30/06/2026 22:00 | 95 | **100** | 0 → 5 |
| 31/08/2026 22:00 | 93 | **98** | 0 → 5 |
| 12/11/2026 23:00 | 92 | **107** | 0 → 15 |

(Sites connus comptés une fois par origine ; nouveaux sites au budget local de 168 h. Les
résultats sont identiques pour les budgets de 24, 72 et 168 h.)

Répartition des 429 cas techniques :

| Statut | Avant (v0.3) | Après (v0.4) |
|---|---:|---:|
| `fallback_complete` | 280 | 0 |
| `complete` | 0 | **355** |
| `unavailable` | 75 | **0** |
| `data_unavailable` | 60 | 60 |
| `stale_history` | 11 | 11 |
| `out_of_scope` | 3 | 3 |

- **Les 75 cas `unavailable`** sont tous des cas de nouveaux sites (25 par budget : 5, 5 et
  15 selon l'origine). Avant, aucun résultat E3 archivé ne correspondait à ces cas techniques
  (`no_precomputed_result`). Après intégration, **les 75 deviennent `complete`, tous avec
  `e3-chronos2-adapted` calculé à la demande**. Le gain vient surtout de l'installation du
  groupe de dépendances `dl` et du branchement de l'adaptation E3, pas d'un nouveau modèle.
- **Les 280 cas de sites connus** passent de `fallback_complete` (médiane, MLP non branché) à
  `complete` avec `e2-hgb`.
- **Les 11 cas `stale_history`** concernent 3 compteurs physiques (âges de 404 à 6 360 h).
- Durée enregistrée : 235,4 s (manifeste) ; l'absence de mise en veille n'a pas été vérifiée.

## 5. Traitement par lots et passage à l'échelle

### 5.1 Ce que j'ai implémenté

`batch.run_batch` traite une liste de cas en **isolant chaque échec** (un cas en erreur ne
bloque pas le lot) et conserve l'ordre, le statut, la méthode et la prévision de chaque cas
(`CaseRun`, `BatchResult`). Deux chargeurs d'historique sont comparables :
`scan_loader` (relit `counts.csv`, 414 Mo, à chaque cas) et `preloaded_loader` (lecture
unique puis découpage par compteur). Le pic mémoire est relevé (`peak_rss_mb`).
`benchmark_scale.py` lance chaque mesure dans un processus neuf et écrit mesures, journal et
résumé.

**Tests :** `tests/test_app_batch.py`, `tests/test_app_benchmark.py`.

### 5.2 Expérience E5-SCALE-001 (mesures vérifiées dans `E5-scalabilite-mesures.json`)

Conditions : **routage v0.1, référence `weekly_naive`, une machine (8 cœurs, 15,8 Go), une
origine de validation**, processus neuf par mesure, 2 ou 3 répétitions propres.

| Cas | Séquentiel, médiane [min–max] | Lot, médiane [min–max] | Accélération | Pic mémoire séq. / lot |
|---:|---:|---:|---:|---:|
| 10 | 35,53 s [35,42–35,64] | 8,96 s [8,77–9,16] | 4,0× | 170,5 / 675 Mo |
| 25 | 100,40 s [90,65–110,16] | 9,65 s [9,65–9,87] | 10,4× | 172 / 676 Mo |
| 50 | 281,84 s [199,62–364,05] | 10,78 s [10,68–10,87] | **26,1×** | 173,9 / 675 Mo |
| 112 | non mesuré | 14,18 s [14,08–14,27] | non affirmé | – / 674,5 Mo |

**Observations :**

- La lecture du fichier domine : sur une mesure détaillée à 25 cas, 8,19 s sur 9,70 s.
- **Compromis mémoire :** le lot consomme environ **quatre fois plus de mémoire**
  (≈ 675 Mo contre ≈ 170 Mo), car tout l'historique est chargé.
- **Cohérence :** à 25 cas, les 600 lignes de prévision sont identiques entre les deux modes
  (`consistency_batch_vs_sequential`).
- Deux mesures perturbées sont conservées mais exclues des médianes ; la forte variance du
  séquentiel à 50 cas reste inexpliquée.

**Décision :** lot pour 10 cas ou plus ; chargement par compteur pour l'usage interactif.

**Limites :** le point d'équilibre à 1–2 cas n'est **pas établi** (une seule mesure, hors
des preuves déposées) ; les mesures n'ont **pas été refaites** avec HGB ou Chronos-2 après
intégration.

## 6. Sélection et comparaison des méthodes

### 6.1 Expérience E5-SELECT-001

**Question :** l'ordre des deux références E2 dans le routage est-il appuyé par la
validation ? `method_selection.py` applique les deux méthodes aux **mêmes cas, mêmes
coupures et mêmes masques**, puis calcule MAE macro, RMSE, biais et un **bootstrap apparié**
par compteur. La règle de décision a été fixée **avant** le calcul (fiche
`reports/experiments/E5-SELECT-001.md`) : préférer la médiane seulement si la différence
moyenne de MAE et la borne haute de son IC 95 % sont négatives.

Résultats (vérifiés dans `reports/experiments/E5-selection/scores.csv`), 6 014 cas de
validation E4 (`proto-v1`), 95 compteurs évaluables, 133 624 heures :

| Méthode | MAE macro | RMSE | Biais | Cas avec repli |
|---|---:|---:|---:|---:|
| `e2-weekly-naive` (J-7) | 29,75 | 53,67 | +2,15 | 628 |
| `e2-weekly-profile-median` (médiane 4 sem.) | **27,01** | **47,02** | +8,15 | 204 |

Différence : **−2,73 vélos/h, IC 95 % [−3,22 ; −2,29]** ; la médiane est meilleure sur 91
compteurs sur 95. Sans les 256 cas périmés (5 758 cas), la conclusion est inchangée.

**Décision :** la règle désigne la médiane ; appliquée dans une étape séparée (v0.3). En
v0.4, ces deux références servent de **replis** après HGB.

### 6.2 Limites

- La médiane **surestime davantage** : biais environ quatre fois plus élevé.
- Un seul été (juillet–août 2026) ; score calculé avec le code V1, **pas un score officiel E4**.
- **La règle n'a pas été testée sur des cas indépendants** de ceux qui ont servi à la
  choisir, contrairement à ce que demande le sujet.
- L'ordre HGB en tête (v0.4) repose sur le choix d'E2, pas sur une comparaison E5.
- Incident consigné : un premier calcul réel a été lancé avant la présentation des
  garde-fous, puis arrêté sur ma consigne vers 500 cas, sans score produit ; le calcul
  définitif a été relancé après approbation explicite.

**Tests :** `tests/test_app_method_selection.py`.

## 7. Workflow et démonstration

`workflow.run_workflow` enchaîne : compteur → historique → contrôle des données → couverture
→ routage → prévision → vérification (`_validation_checks`) → explication lisible
(`_explanation`), et produit un résultat JSON par scénario et un rapport Markdown
(`render_markdown`). Il s'arrête **avant** la révélation des observations et le score. Une
vérification croisée (`_cross_check`) compare couverture et routage seul.

Démonstration refaite sur `dev` (`reports/experiments/E5-workflow-demo-dev/`, statuts
vérifiés dans les fichiers JSON) :

| Scénario | Statut final | Commentaire |
|---|---|---|
| R1 site connu récent | `complete` | HGB |
| R2 site connu périmé | `stale_history` | refus motivé |
| R3 nouveau site | `complete` | Chronos-2 adapté calculé à la demande |
| R4 erreur E3 enregistrée | `data_unavailable` | routage seul : `error` (incohérence I1) |
| R5 nouveau site sans donnée | `data_unavailable` | routage seul : `unavailable` (I1) |
| R6 méthode indisponible | `complete` | avec le groupe `dl`, Chronos-2 est disponible : la situation n'est plus reproduite sur ce cas |
| R7 hors périmètre | `out_of_scope` | exclusion visible |

Ce sont des **exemples choisis**, pas un échantillon représentatif. Les situations
« résultat enregistré » et « méthode indisponible » restent couvertes par les tests
synthétiques. La démonstration initiale (`E5-workflow-demo/`, v0.3) est conservée pour
comparaison.

**Tests :** `tests/test_app_workflow.py`.

## 8. Expérimentation du cache

### 8.1 Protocole

Expérience E5-CACHE-001 (`cache_experiment.py`, fiche `reports/experiments/E5-CACHE-001.md`),
**prototypes isolés** non appelés par l'application :

- **C1** : historique découpé par compteur ;
- **C2** : prévision routée, indexée par une clé (cas, méthode, version du routage,
  empreinte de l'instantané, des prévisions E3 et des modèles) ;
- **C3** : index des résultats E3 archivés.

Règle annoncée avant mesure : chaud ≤ 50 % du froid, sorties identiques et tests
d'invalidation réussis.

### 8.2 Déroulement et résultats

La **première exécution (24/11) est invalide** : une mise en veille de Windows (≈ 2 h) a
faussé les durées ; aucune conclusion n'en a été tirée et elle est conservée dans
`E5-cache/`. Après correction (clé C2, garde-fou de durée, masquage d'un chemin personnel),
une **relance unique approuvée (25/11)** a produit des mesures complètes
(`E5-cache-rerun/summary.json`, vérifié) :

| Couche, scénario | Froid (médiane) | Chaud (médiane) | Chaud / froid |
|---|---:|---:|---:|
| C1, un compteur (S1) | 3,497 s | 0,0025 s | 0,07 % |
| C2, même cas (S2) | 0,121 s | 0,0116 s | 9,6 % |
| C1, 25 cas (S3) | 9,313 s | 1,788 s | 19,2 % |
| C2, 25 cas (S3) | 9,313 s | 0,248 s | 2,7 % |
| C3, 15 cas (S4) | 0,925 s | 0,095 s | 10,3 % |

Sorties identiques : S1, 25/25 cas S3, 15/15 cas S4. Coût : C1 occupe 110,1 Mo sur disque.

### 8.3 Pourquoi aucun cache n'a été intégré

Les trois couches satisfont la règle de performance, mais **cela ne suffit pas pour les
intégrer** :

- la clé de C2 ne contient **pas l'empreinte du code E2/E3** : un calcul modifié sans
  changement de version du routage pourrait servir un résultat périmé ;
- l'empreinte de l'instantané est **lue** dans un fichier de contexte, pas recalculée ;
  vérifier `counts.csv` (414 Mo) à chaque requête n'a pas été chronométré et pourrait
  annuler le gain ;
- `context_version` valait `None` ; le point d'équilibre « 0 » de C2 n'est pas interprétable ;
- une seule machine, une origine, 25 cas ; le cache disque de Windows n'a pas été vidé ;
- le stockage et l'invalidation devraient être décidés avec E1/E2/E3.

**Décision :** aucune intégration ; C1 pourrait être envisagé pour l'interactif après ces
choix.

**Tests :** `tests/test_app_cache_experiment.py` (dont tests d'invalidation).

## 9. Tests automatisés et validation

### 9.1 Mes fichiers de tests

| Fichier | Fonctions `test_` | Contenu principal |
|---|---:|---|
| `test_app_orchestration.py` | 15 | Catalogue, refus, erreurs, 24 horizons |
| `test_app_routing.py` | 27 | Éligibilité, fraîcheur, ordre, replis |
| `test_app_coverage.py` | 21 | Niveaux de couverture, dénominateurs, statuts |
| `test_app_coverage_report.py` | 13 | Colonnes du gabarit, reproductibilité |
| `test_app_coverage_app.py` | 3 | Vue Streamlit (rendu sans exception) |
| `test_app_batch.py` | 13 | Isolation des échecs, ordre, chargeurs |
| `test_app_benchmark.py` | 11 | Mesures et résumés |
| `test_app_method_selection.py` | 22 | Mêmes cas, masques, bootstrap |
| `test_app_workflow.py` | 16 | Parcours R1–R7, vérifications |
| `test_app_cache_experiment.py` | 24 | Clés, invalidation, sorties identiques |
| `test_app_integration_dev.py` | 6 | Équivalence avec l'interface sur données réelles |
| **Total** | **171** | 171 tests collectés par pytest le 29/11/2026 |

### 9.2 Tests d'intégration sur données réelles (`test_app_integration_dev.py`)

- `test_hgb_matches_interface`, `test_mlp_a_matches_interface` : mes prévisions sont
  **identiques** à celles de l'interface pour le même cas ;
- `test_archived_adaptation_matches_interface` : archives adapté/gelé identiques, chaque
  méthode recevant son propre `method_run_id` ;
- `test_live_chronos_matches_interface` : Chronos-2 à la demande égal à l'interface à une
  **tolérance absolue de 1e-6** (`assert_series_equal(..., atol=1e-6)`) ;
- `test_routing_selects_hgb_for_a_known_site` et
  `test_stopped_counter_is_refused_with_explicit_reason` (§3.3).

Ces tests sont ignorés si l'instantané E1 n'est pas extrait (`./run.sh demo`).

### 9.3 Suite complète du dépôt

Résultat **relancé et vérifié le 29/11/2026** sur la branche `Team5-elie-passage-echelle`
(`.venv\Scripts\python.exe -m pytest -q`, groupes `dev` et `dl` installés, instantané extrait) :

| Mesure | Résultat |
|---|---|
| Tests réussis (tout le dépôt, toutes équipes) | **740** |
| Échecs | **0** |
| Tests sautés | **1** — `tests/test_app_coverage.py:280`, qui ne s'exécute que si Chronos n'est **pas** installé (sinon il chargerait le vrai modèle) |
| Durée | 164,9 s |
| Dont tests E5 (`tests/test_app_*.py`) collectés | 171 |

Ruff ne signalait aucune erreur sur mes fichiers lors de l'intégration du 28/11 (non relancé
pour ce journal).

## 10. Résultats expérimentaux

| Expérience / mesure | Résultat principal | Preuve | Nature |
|---|---|---|---|
| Couverture intégrée (E5-COUV-001) | 100 / 98 / 107 compteurs complets sur 113 (contre 95 / 93 / 92) ; 5 / 5 / 15 nouveaux sites (contre 0) ; 75 cas `unavailable` → `complete` | `E5-couverture-dev/`, `E5-couverture/` | Mesure sur données réelles, origines techniques |
| Passage à l'échelle (E5-SCALE-001) | 4,0× à 26,1× plus rapide en lot ; ≈ 4× plus de mémoire ; sorties identiques à 25 cas | `E5-scalabilite*.{md,json,jsonl,txt}` | Expérience, routage v0.1 |
| Sélection (E5-SELECT-001) | Médiane : −2,73 vélos/h de MAE macro, IC 95 % [−3,22 ; −2,29] ; biais plus élevé | `E5-SELECT-001.md`, `E5-selection/` | Expérience, pas un score E4 |
| Cache (E5-CACHE-001) | Chaud entre 0,07 % et 19,2 % du froid ; non intégré | `E5-CACHE-001.md`, `E5-cache-rerun/` | Prototype isolé |
| Parcours (E5-PARCOURS-001) | 7 scénarios : 3 prévisions complètes, 4 refus motivés | `E5-workflow-demo-dev/` | Démonstration |
| Équivalence avec l'interface | Identique (HGB, MLP A, archives), 1e-6 (Chronos-2 live) | `tests/test_app_integration_dev.py` | Test automatisé |

**Point d'attention :** l'origine du 12/11/2026 (heures cibles le 13/11) se situe dans la
période de test final déclarée (01/10–14/11/2026, `config/project.yaml`). Ses prévisions ont
été produites pendant cette période, **sans révéler les observations ni calculer de scores**.

## 11. Difficultés rencontrées et limites

### 11.1 Difficultés techniques résolues

- **Collision de noms :** à l'intégration, `src/app/service.py` existait déjà sur `dev` avec
  une autre API (interface). Plutôt que de le modifier, j'ai renommé mon module en
  `orchestration.py` et branché ses adaptateurs sur les fonctions de l'interface.
- **Défaut réel corrigé :** la lecture des archives E3 par ordre de fichier aurait servi
  « adapté v1 » à la place de « gelé » pour un même cas (7 archives sur `dev`). Correction :
  sélection par `method_run_id` via `service.archived_forecasts`.
- **Évolutions amont :** `MIN_HISTORY_HOURS` retiré de `baseline.py` par E2 (`857ef58`) → minimum dérivé
  de `baseline.SEASONAL_LAG` ; HGB/MLP échouant sans `context.csv` → méthode écartée avant
  calcul avec une raison explicite.
- **Environnement :** `dev` importe PyTorch ; installation du groupe `dl`
  (`uv sync --locked --group dev --group dl`).
- **Mises en veille de Windows :** elles ont invalidé une durée de couverture (2 373 s) et la
  première exécution du cache ; ces mesures ont été écartées et non interprétées.
- **Compteur arrêté prévu « complet » :** découvert en revue, corrigé par le contrôle de
  fraîcheur (v0.2).

### 11.2 Limites et incohérences non résolues

- **Routage, seuils et statuts provisoires**, non validés par E4 ni par le professeur
  (protocole `validated_at: null`).
- **I1 :** pour R4 et R5, la couverture refuse (`data_unavailable`) alors que le routage seul,
  utilisé par `batch`, renvoie `error` ou `unavailable`. Documenté, **non corrigé**.
- Pas de test de la règle sur des cas indépendants ni sur `S_test_new` après gel.
- Mesures d'échelle non refaites avec HGB/Chronos-2 ; point d'équilibre à 1–2 cas non établi.
- Absence de mise en veille non vérifiée pour la durée de couverture de 235,4 s.
- Aucun retour ni usage par un partenaire n'est documenté.
- Journal reconstruit a posteriori : dates des journées J1–J3 et période du 10 au 24/11
  non documentées.

## 12. Gestion collaborative avec Git et GitHub

- **Règle suivie :** ne modifier **aucun fichier d'un autre membre ou d'une autre équipe** ;
  seuls mes modules E5 sont adaptés.
- **Audit en lecture seule** de `dev` au commit `18788a3` (216 commits depuis ma base
  initiale `73478fd`), puis création de la branche personnelle `Team5-elie-passage-echelle`
  depuis `origin/dev`. Le travail de fiabilité de `Team5-fiabilité`, non fusionné dans `dev`,
  n'a pas été intégré.
- **Commits sur ma branche** (base : `43401e0`, `dev` après la fusion de la PR #72) :
  - `9d57b00` (28/11/2026) — *feat(e5): couche réseau et lots intégrée à l'application de
    l'équipe 5* ;
  - `002972d` (29/11/2026) — *docs(e5): ajout du bilan de contribution individuel*.
- **Empreinte vérifiée :** les 71 fichiers modifiés par rapport à la base sont **tous des
  ajouts** ; aucun fichier existant n'est modifié ni supprimé.
- **Pull Request #73** vers `dev` : **ouverte, fusionnable selon GitHub, en attente de revue
  et de fusion par l'équipe** (état consulté le 29/11/2026). Elle n'est pas fusionnée.

## 13. Bilan des réalisations

| Contribution | Travail réalisé | Nature |
|---|---|---|
| Orchestration | Catalogue E2/E3, `request_forecast`, statuts et raisons explicites | Implémenté |
| Routage | v0.1 → v0.4, fraîcheur, replis expliqués | Implémenté, provisoire |
| Couverture | Classement du réseau, rapport au format du contrat, vue Streamlit séparée | Implémenté |
| Lots | `run_batch`, isolation des échecs, deux chargeurs | Implémenté |
| Passage à l'échelle | Jusqu'à 26,1× plus rapide, ≈ 4× plus de mémoire | Expérience |
| Sélection | Médiane vs J-7, bootstrap apparié, règle annoncée avant calcul | Expérience |
| Parcours | Démonstration R1–R7 vérifiée et expliquée | Implémenté (CLI) |
| Cache | Trois prototypes mesurés, décision motivée de non-intégration | Prototype isolé |
| Intégration | Adaptateurs vers `service.py`, défaut des archives corrigé, équivalence testée | Implémenté |
| Tests | 11 fichiers `tests/test_app_*.py` | Implémenté |
| Documentation | Rapport technique, journal, présentation, preuves reproductibles | Rédigé |
| Publication | Branche personnelle, PR #73 soumise à revue | En attente de revue |

## 14. Conclusion personnelle

Mon travail a consisté à transformer des méthodes de prévision dispersées entre les équipes
en une chaîne capable de traiter **tout le réseau** : pour chaque compteur, elle produit une
prévision de 24 h vérifiée ou un refus motivé, sans jamais inventer de valeur. Après
intégration à l'application de l'équipe, la couverture passe à 98–107 compteurs sur 113
selon l'origine, et les nouveaux sites sont désormais couverts grâce au branchement de
Chronos-2 adapté v2.

Les expériences m'ont appris à annoncer une règle avant de mesurer, à écarter des mesures
faussées (mises en veille) plutôt qu'à les interpréter, et à distinguer un gain de
performance d'une raison suffisante pour intégrer (cas du cache). L'intégration m'a appris
à adapter mon code aux évolutions des autres équipes sans modifier leurs fichiers et à
vérifier l'équivalence des résultats sur données réelles.

Il reste à faire valider le routage et les seuils par E4 et le professeur, à corriger
l'incohérence I1 et à tester la règle sur des cas indépendants. Ce projet m'a apporté des
compétences en Python, pandas, conception d'API, tests automatisés, mesure de performance,
méthodologie expérimentale et collaboration avec Git et GitHub.

---

## 15. Références techniques

**Code (`src/app/`)** : `orchestration.py`, `routing.py`, `coverage.py`,
`coverage_report.py`, `coverage_app.py`, `batch.py`, `benchmark_scale.py`,
`method_selection.py`, `workflow.py`, `cache_experiment.py`.

**Tests (`tests/`)** : `test_app_orchestration.py`, `test_app_routing.py`,
`test_app_coverage.py`, `test_app_coverage_report.py`, `test_app_coverage_app.py`,
`test_app_batch.py`, `test_app_benchmark.py`, `test_app_method_selection.py`,
`test_app_workflow.py`, `test_app_cache_experiment.py`, `test_app_integration_dev.py`.

**Preuves (`reports/experiments/`)** : `E5-couverture-dev.md` et `E5-couverture-dev/`,
`E5-couverture.md` et `E5-couverture/`, `E5-workflow-demo-dev.md` et
`E5-workflow-demo-dev/`, `E5-workflow-demo.md` et `E5-workflow-demo/`, `E5-SELECT-001.md`
et `E5-selection/`, `E5-CACHE-001.md`, `E5-cache/` et `E5-cache-rerun/`,
`E5-scalabilite.md`, `E5-scalabilite-mesures.json`, `E5-scalabilite-journal.jsonl`,
`E5-scalabilite-log.txt`.

**Documentation (`reports/individual/`)** :
`E5-application-passage-echelle-rapport-final.md` (rapport technique, §13 : intégration),
`elie-chahoud-README.md`, `elie-chahoud-bilan-E5.md`.

**Composants réutilisés sans modification** : `src/app/service.py` et
`src/app/streamlit_app.py` (Sandra Oubakouk, Emmanuelle Nguyen), `src/app/README.md`
(plusieurs auteurs), modèles E2 (`predict_24h`, HGB, MLP, références), E3 (Chronos-2 gelé et
adapté, archives), données E1 (`hist-20261117`), cas et protocole E4 (`proto-v1`).

**Publication** : branche `Team5-elie-passage-echelle`, commits `9d57b00` et `002972d`,
Pull Request #73 (https://github.com/SandraOub20/ParisPulse/pull/73), ouverte.

**Reproduction** (Windows, après `uv sync --locked --group dev --group dl` et extraction de
l'instantané) :

```powershell
.venv\Scripts\python.exe -m pytest -q (Get-ChildItem tests\test_app_*.py).FullName
uv run --locked --group dl python -m streamlit run src/app/coverage_app.py
```

Les commandes exactes de chaque mesure figurent dans son manifeste.

---

## Annexe A — Chronologie détaillée (reconstruction rétrospective)

Format d'origine conservé de manière condensée. *Confirmée* : événement horodaté. Les heures
situent des événements enregistrés et **ne mesurent pas un temps de travail**. Les nombres de
tests indiqués sont ceux de chaque étape (hors tests nécessitant `torch` avant le 28/11).

| N° | Date, heures | Étape | Résultat et décision |
|---|---|---|---|
| 1 | 10/11, 16:39–16:44 | Clone local, passage sur `Team5-eval` (`9b5a6b8`) | Aucune contribution E5 établie par cette preuve |
| – | 10/11 → 24/11 | Aucune activité documentée | Absence de preuve ≠ absence de travail ; à compléter |
| 2 | 24/11, 10:33–10:47 | Branche et périmètre (`Team5-fiabilité`, `73478fd`) | Rôle fixé : application et passage à l'échelle ; se limiter à mes modules |
| 3 | 24/11, 10:48–10:56 | Service d'orchestration | 10 tests réussis après installation de l'environnement |
| 4 | 24/11, 10:56–10:59 | Routage v0.1 | 22 tests ; ordre non fondé sur des scores, déclaré provisoire |
| 5 | 24/11, 11:00–11:04 | Couverture du réseau | 36 tests ; éligibilité et réussite séparées |
| 6 | 24/11, 14:52–15:23 | Lots et mesures d'échelle | 4× à 26×, ≈ 4× mémoire ; benchmark réduit, mesures perturbées exclues ; 60 tests E5 |
| 7 | 24/11, 15:27–15:35 | Revue technique, fraîcheur v0.2 | Mission jugée non terminée par la revue ; seuil 168 h ; 74 tests |
| 8 | 24/11, 15:36–15:51 | Rapport de couverture | 429 lignes, régénération identique ; 87 tests |
| 9 | 24/11, 15:53–16:11 | E5-SELECT-001 : fiche et essai à blanc | Lancement prématuré arrêté vers 500 cas sur ma consigne, sans score ; 109 tests E5 |
| 10 | 24/11, 18:22–18:44 | E5-SELECT-001 : comparaison réelle | Médiane 27,01 contre 29,75 ; −2,73 [−3,22 ; −2,29] |
| 11 | 24/11, 18:54–19:38 | Routage v0.3 | Médiane avant J-7 ; durée de 2 373 s invalidée (veille) ; 116 tests E5 |
| 12 | 24/11, 19:47–19:57 | Parcours R1–R7 | 2 prévisions sur 7 ; incohérence I1 documentée ; 132 tests E5 |
| 13 | 24/11, 19:59–22:07 | E5-CACHE-001, première exécution | Invalide (veille 20:06–22:06) ; aucune conclusion ; 151 tests E5 |
| 14 | 25/11, 14:19–14:27 | E5-CACHE-001, corrections et relance | 43 exécutions en 140 s ; règle satisfaite ; aucune intégration ; 156 tests E5 |
| 15 | 25/11, 14:27–14:45 | Audit et rapport technique | 156 tests E5, 379 dans le dépôt ; 11 incohérences consignées |
| 16 | 28/11 | Intégration à `dev` (`18788a3`) | `orchestration.py`, routage v0.4, adaptateurs, défaut des archives corrigé ; 740 réussis, 0 échec, 1 sauté |
| 17 | 28–29/11 | Publication | Commits `9d57b00` et `002972d`, PR #73 ouverte vers `dev` |

**Contributions d'autrui :** E1 (données, inventaire, instantané `hist-20261117`) ; E2
(références, HGB, MLP A/B, chargeur, `predict_24h`) ; E3 (Chronos-2 gelé et adapté v2,
prévisions archivées) ; E4 (cas, protocole, cadre d'évaluation) ; autres membres E5
(interface Streamlit et `service.py` : Sandra Oubakouk, Emmanuelle Nguyen ; évaluation E4
dans l'interface : Giovanni, Sandra Oubakouk ; `src/app/README.md` : plusieurs auteurs ;
squelette du dépôt : Emmanuelle Nguyen).

**À compléter par Elie Chahoud :** dates des journées J1–J3, période du 10 au 24/11,
retours éventuels de partenaires.
