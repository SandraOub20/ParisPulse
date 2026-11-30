# E5-SCALE-001 - Passage à l'échelle : traitement séquentiel contre traitement par lot

- **Date, équipe, responsable :** 24/11/2026, E5, responsabilité « Application et passage à l'échelle ».
- **Partenaires :** aucun contacté. Composants réutilisés sans modification : chargeur
  `counts_history_loader` et référence `weekly_naive` (E2), prévisions Chronos-2 gelé
  enregistrées (E3), cas `proto-v1` (E4), instantané `hist-20261117` (E1),
  `v1_service.load_counter_history` (V1 E5).
- **Statut :** mesure technique de coût. Aucune performance de prévision (MAE) n'est évaluée ici.
- **Version du routage :** toutes les mesures ont été faites avec `e5-routing-v0.1`. Le
  code actuel est en `e5-routing-v0.3` (routage E5 provisoire) : v0.2 a ajouté le contrôle
  de fraîcheur (effet analysé au §12, sans nouvelle mesure) ; v0.3 place la médiane sur
  4 semaines avant la valeur à J-7 pour les sites connus (§13). Les mesures ci-dessous ne
  sont pas refaites.

> **Deux types de résultats sont strictement séparés dans ce document.**
> Les §4–§7 sont des **mesures réelles** sur l'instantané `hist-20261117`.
> Le §9 décrit des **tests synthétiques** : ils vérifient le code, ils ne mesurent rien sur Paris.

## 1. Question et hypothèse

Le service E5 peut-il traiter de nombreux compteurs en temps raisonnable ? Le chargement
de l'historique est-il le facteur limitant, et la lecture unique de `counts.csv`
(traitement par lot) réduit-elle le temps total par rapport à une relecture par cas
(traitement séquentiel) ?

## 2. Facteur modifié et facteurs conservés

| | Séquentiel | Lot |
|---|---|---|
| Chargement de l'historique | `v1_service.load_counter_history` : relit `counts.csv` (414 Mo) **pour chaque cas** | `counts_history_loader` (E2) : lit `counts.csv` **une fois**, découpe par compteur |
| Routage, méthodes, statuts | `batch.run_batch` → `routing.route_forecast` → `service.request_forecast` | identique |

Conservés : mêmes cas, même instantané, même origine, même latence (24 h, configuration
commune), même règle de routage (`e5-routing-v0.1`), même machine, aucune autre charge
volontaire. Seul le chargement de l'historique change.

## 3. Méthodologie

- **Données :** instantané réel `hist-20261117` (113 compteurs, 3 053 599 lignes horaires,
  `counts.csv` = 414 Mo), extrait hors du dépôt.
- **Cas :** cas officiels E4 `proto-v1`, lus sur la branche `Team4` (non fusionnée dans
  `dev`), **split validation uniquement**, origine `2026-06-30T22:00Z` : 112 cas sur
  102 compteurs (97 sites connus, 15 nouveaux sites = 5 compteurs × budgets 24/72/168 h).
- **Échantillons :** sous-ensembles de 10, 25 et 50 cas, choisis de façon déterministe et
  répartie (`select_cases` : tri par `case_id`, indices régulièrement espacés). Les
  deux modes reçoivent exactement les mêmes cas pour une taille donnée.
- **Isolation :** chaque mesure tourne dans un processus Python neuf
  (`python -m src.app.benchmark_scale --worker`), donc sans état partagé.
- **Temps :** `end_to_end_seconds` = lecture initiale (lot uniquement) + traitement de
  tous les cas, chronométré avec `time.perf_counter` dans le processus.
- **Mémoire :** pic de mémoire résidente du processus (`psutil`, `peak_wset` sous
  Windows), imports compris (≈ 79 Mo après imports).
- **Volume d'entrée :** lignes d'historique transmises au routage et volume de
  `counts.csv` lu sur disque. **Volume de sortie :** lignes de prévision (24 par cas).
- **Répétitions :** au moins 2 mesures propres par mode et par taille ; médiane, min et max.
- **Mesures perturbées :** deux mesures ont tourné pendant que des tests et un linter
  s'exécutaient sur la même machine. Elles sont **conservées mais exclues des médianes**.
- **Traçabilité :** toutes les mesures sont dans `E5-scalabilite-mesures.json`.
  - Le détail complet de chaque mesure est dans `E5-scalabilite-journal.jsonl`, pour celles exécutées après l'ajout du journal.
  - Les mesures antérieures n'ont conservé que leur ligne de log : `E5-scalabilite-log.txt` (temps et pic mémoire).
  - Une mesure présente à la fois dans le journal et dans le log n'est comptée qu'une fois.
- **Commande de reprise utilisée :** `--resume`. Elle n'exécute que les répétitions propres manquantes.

## 4. Environnement (mesures réelles)

| Élément | Valeur |
|---|---|
| Processeur | Intel Core i7-1165G7 @ 2,80 GHz, 8 threads |
| Mémoire | 15,8 Go |
| Système | Windows 11 Pro (10.0.26200) |
| Python / pandas / NumPy | 3.11.9 / 2.3.3 / 2.4.6 (environnement `uv.lock`) |
| Stockage | `counts.csv` sur disque local (CSV, sans index) |
| Paquets absents | `torch`, `chronos` (groupe DL optionnel non installé) |

## 5. Résultats mesurés (réels)

### 5.1 Temps de bout en bout et mémoire

| Cas | Mode | Mesures propres | Médiane (s) | Min – max (s) | s / cas (médiane) | Pic mémoire (Mo) |
|---:|---|---:|---:|---|---:|---:|
| 10 | séquentiel | 2 | **35,53** | 35,42 – 35,64 | 3,55 | 170,5 |
| 10 | lot | 3 | **8,96** | 8,77 – 9,16 | 0,90 | 675 |
| 25 | séquentiel | 2 (+1 perturbée) | **100,41** | 90,65 – 110,16 | 4,02 | 172 |
| 25 | lot | 3 | **9,65** | 9,65 – 9,87 | 0,39 | 676 |
| 50 | séquentiel | 2 | **281,84** | 199,62 – 364,05 | 5,64 | 173,9 |
| 50 | lot | 3 | **10,78** | 10,68 – 10,87 | 0,22 | 675 |

Mesures perturbées, exclues des médianes : séquentiel 25 cas = 148,89 s ; lot 112 cas = 19,38 s.

**Rapport des médianes (séquentiel / lot) :** 4,0× à 10 cas ; 10,4× à 25 cas ; 26,1× à 50 cas.

**Mesure complémentaire, lot uniquement :** lot sur les 112 cas = **14,18 s** (médiane de
14,08 et 14,27 s ; 0,13 s/cas ; 675 Mo). Le mode séquentiel n'a pas été mesuré à 112 cas
(périmètre réduit, voir §8) : aucune comparaison n'est donc affirmée à cette taille.

### 5.2 Décomposition du coût du lot (mesure détaillée, 25 cas)

| Étape | Mesure |
|---|---|
| Lecture et découpage de `counts.csv` (une fois) | 8,19 s |
| Routage et prévision des 25 cas | 1,51 s (≈ 0,06 s/cas) |
| Total | 9,70 s |

Le coût fixe de lecture représente **84 %** du temps à 25 cas. La pente observée entre
10 et 50 cas (8,96 → 10,78 s, soit ≈ 0,05 s par cas supplémentaire) est cohérente avec ce
coût unitaire de routage.

### 5.3 Volumes d'entrée et de sortie

| Cas | Mode | Lignes d'historique transmises | Mémoire de ces lignes | `counts.csv` lu sur disque | Lignes de sortie |
|---:|---|---:|---:|---:|---:|
| 25 | séquentiel | 675 575 | 27,1 Mo | 9 871 Mio (25 × 395 Mio) | 600 |
| 25 | lot | 675 575 | 32,2 Mo¹ | 395 Mio (une fois) | 600 |
| 50 | séquentiel | 1 351 150 | 54,1 Mo | 19 742 Mio (50 × 395 Mio) | 1 200 |

¹ Le chargeur E2 ajoute la colonne `count_e1` (valeur livrée par E1), d'où le volume supérieur.
Le lot garde en mémoire **tout** l'historique (113 compteurs), d'où le pic de 675 Mo quel
que soit le nombre de cas.

### 5.4 Résultats des cas et cohérence

| Mesure détaillée | Réussis (24 h) | Partiels | Indisponibles | Échecs |
|---|---:|---:|---:|---:|
| séquentiel 25 cas | 25 | 0 | 0 | 0 |
| séquentiel 50 cas (2 répétitions) | 50 | 0 | 0 | 0 |
| lot 25 cas (contrôle de cohérence) | 25 | 0 | 0 | 0 |

**Cohérence lot / séquentiel :** pour les 25 mêmes cas, les 600 lignes `case_id, horizon,
y_pred, prediction_status` sont **strictement identiques**. Le gain de temps ne modifie
aucune prévision.

Les comptes de statuts des mesures de lot à 10, 50 et 112 cas n'ont pas été conservés :
ces mesures datent d'avant l'ajout du journal. Ils ne sont pas reconstruits ici.

## 6. Analyse et goulots d'étranglement

1. **Mode séquentiel : relire le CSV complet pour chaque cas est le goulot.**
   - Chaque cas relit les 414 Mo, soit 3,6 à 4 s par cas dans les meilleures mesures.
   - Le volume lu croît linéairement : 19,7 Gio pour 50 cas.
   - Le temps par cas augmente aussi avec la taille (3,55 → 4,02 → 5,64 s, médianes). La dispersion à 50 cas est forte (199,6 contre 364,1 s) et sa cause n'est pas identifiée : la seconde répétition est uniformément plus lente (7,3 s/cas en moyenne contre 4,0 s). Aucune conclusion n'est tirée de cet écart.
2. **Mode lot : le coût est fixe et dominé par la lecture.**
   - 8,2 s de lecture et d'analyse des dates pour 3 millions de lignes, puis environ 0,06 s par cas.
   - Le temps total varie peu entre 10 et 112 cas (8,96 → 14,18 s).
3. **Compromis mémoire.**
   - Le lot consomme environ 4 fois plus de mémoire (675 contre 172 Mo) car tout l'historique reste chargé.
   - Sur cette machine (15,8 Go), ce n'est pas limitant. Cela le deviendrait avec un historique beaucoup plus long ou plus de compteurs.
4. **Point d'équilibre.**
   - Une mesure exploratoire unique à 2 cas (non répétée, hors tableau) donne 7,17 s en séquentiel contre 8,44 s en lot.
   - Le séquentiel n'est donc compétitif que pour 1 à 2 cas, c'est-à-dire l'usage interactif d'un seul compteur.
   - À partir de 10 cas, le lot est mesuré 4 fois plus rapide.

## 7. Cache et pré-calcul (constat, aucun cache implémenté)

L'implémentation d'un cache persistant n'est pas faite ici : sa responsabilité dans
l'équipe 5 n'est pas confirmée.

**Existant dans le dépôt :**

| Élément | Où | Rôle |
|---|---|---|
| `st.cache_data` | `src/app/v1_app.py` (V1) | inventaire et historique **d'un compteur**, clé = chemin + date de modification |
| `lru_cache` | `src/common/config.py` | configuration lue une fois |
| Historique en mémoire | `counts_history_loader` (E2) | lecture unique (mode lot mesuré ci-dessus) |
| Prévisions enregistrées | `data/prediction_results/EXP-E3/` | 930 cas Chronos-2 gelé, split validation, origines du 30/06 au 30/08/2026 |
| `cache_hit` | `RunCost` (`schemas.py`) | champ prévu, jamais renseigné à ce jour |
| `artifacts/cache/` | consignes uniquement | clé à définir : instantané, contexte, protocole, cas, modèle, support, routage |

**Ce qui pourrait être mis en cache, et quand l'invalider :**

| Candidat | Gain attendu d'après les mesures | Invalidation |
|---|---|---|
| Historique analysé, par instantané (ex. Parquet par compteur) | vise le coût fixe de lecture de 8,2 s (84 % du lot à 25 cas). **Gain non mesuré.** | `snapshot_id` ou empreinte de `counts.csv`, version du chargeur, politique de valeurs (`measured` / `e1_filled`) |
| Prévision routée par cas | au plus ≈ 0,06 s par cas pour la référence E2 : **faible**. Plus utile pour un modèle coûteux (Chronos en direct, non mesuré ici). | `snapshot_id`, `context_version`, `protocol_id`, `case_id`, méthode et `model_run_id`, `support_id` / `adaptation_id`, `routing_version`, latence de publication |
| Index des prévisions E3 enregistrées, par `case_id` | aujourd'hui, chaque cas nouveau site relit le fichier E3 (6,9 Mo). **Coût non isolé dans ces mesures.** | empreinte du fichier E3, `method_run_id` |

**Risques :**
- servir une prévision périmée après un changement de données, de protocole, de modèle ou de routage ;
- masquer la reproductibilité : la référence doit rester recalculable, sans cache, pour un autre cas ;
- augmenter la mémoire ou le disque ;
- mélanger des résultats de versions différentes si la clé est incomplète.

Les observations cibles ne doivent jamais entrer dans une prévision mise en cache.

## 8. Limites

- **Une seule machine, une seule origine** (validation, 30/06/2026), peu de répétitions (2 ou 3).
- **Périmètre réduit sur demande :** 10, 25 et 50 cas dans les deux modes. Le séquentiel à 112 cas n'a pas été exécuté (environ 7 à 12 min par répétition d'après les mesures à 50 cas) ; seul le lot l'a été.
- **Forte variance du séquentiel à 50 cas**, de cause non identifiée.
- **Détail incomplet pour les mesures antérieures au journal :** les mesures de lot à 10, 25, 50 et 112 cas et les séquentielles à 10 et 25 cas (répétition 1) n'ont que leur temps et leur pic mémoire.
- **Mesures perturbées :** deux mesures (séquentiel 25 rép. 1, lot 112 rép. 1) ont tourné pendant des tests sur la même machine ; elles sont exclues. Deux exécutions du linter (moins d'une seconde chacune) ont eu lieu pendant le séquentiel 50 rép. 1 ; ce n'est pas considéré comme une perturbation.
- **Méthodes réellement exécutées :**
  - sites connus : uniquement la référence E2 `weekly_naive` (le MLP E2 n'est pas branché) ;
  - nouveaux sites : prévisions E3 enregistrées (Chronos non installé), donc sans coût d'inférence.
- **Pic mémoire mesuré pour tout le processus**, imports compris (≈ 79 Mo).
- **Cas E4** lus sur une branche non fusionnée, susceptibles d'évoluer.
- **Le cache n'est pas implémenté :** les gains de cache cités au §7 ne sont pas mesurés.

## 9. Tests synthétiques (vérification du code, aucune mesure réelle)

| Fichier | Tests | Objet |
|---|---:|---|
| `tests/test_app_batch.py` | 13 | résultats mixtes ; un échec de lecture, de routage ou une ligne de cas invalide n'arrête pas le lot ; résultat partiel ; entrées vides ; **mêmes sorties avec chargeur séquentiel et chargeur en mémoire** ; métriques cohérentes ; suivi mémoire ; sélection déterministe des cas |
| `tests/test_app_benchmark.py` | 11 | journal sans doublons (`run_id` ou ligne identique) ; une mesure présente dans le journal et le log comptée une fois ; reprise qui compte les seules mesures uniques et propres ; mesures perturbées jamais dans les médianes (médiane `None` si aucune mesure propre) ; aucun détail inventé pour une mesure texte |

## 10. Décision et recommandations

1. **Utiliser le mode lot pour tout traitement de plus de quelques cas** (couverture du réseau, évaluation, export de plusieurs études) : 4 à 26 fois plus rapide mesuré de 10 à 50 cas, avec des sorties identiques.
2. **Garder le chargement par compteur pour l'usage interactif d'un seul compteur**, où la lecture complète n'est pas rentabilisée.
3. **Priorité suivante : réduire le coût fixe de lecture** (format colonne indexé par compteur, ou historique gardé en mémoire par l'application). C'est le premier poste de coût mesuré. Le format des données relève d'E1 : à proposer, sans modifier leurs fichiers.
4. **Mesurer avant d'introduire un cache de prévisions :** pour la référence E2, le gain potentiel est faible (≈ 0,06 s/cas). Il ne deviendra pertinent qu'avec un modèle coûteux exécuté à la demande.
5. **À compléter :** séquentiel à 112 cas, autres origines, Chronos en direct si le groupe DL est installé, et mesure isolée de la lecture des prévisions E3.

## 11. Fichiers

- Code : `src/app/batch.py`, `src/app/benchmark_scale.py` (réutilisent `routing`, `service` et `coverage`).
- Données de résultats : `E5-scalabilite-mesures.json` (synthèse et mesures uniques), `E5-scalabilite-journal.jsonl` (détail complet), `E5-scalabilite-log.txt` (log de l'exécution initiale).
- Retour d'un partenaire et preuve d'utilisation : non sollicités (travail individuel).

## 12. Mise à jour : routage v0.2 (contrôle de fraîcheur)

**Changement.** `e5-routing-v0.2` ajoute un contrôle de fraîcheur : une méthode calculée à
la demande est écartée (`stale_history`) si la dernière mesure publiée se termine plus de
**168 h** avant la coupure d'information. Ce seuil est **provisoire, choisi par E5, non
validé scientifiquement** (`routing.MAX_HISTORY_AGE_HOURS`, `FRESHNESS_STATUS =
provisional_not_validated`). Il a été introduit après l'audit, qui avait montré sur
données réelles que des compteurs arrêtés depuis des mois recevaient une prévision
« complète » issue du repli de la référence E2 sur des semaines anciennes.

**Effet sur les mesures de ce rapport (vérifié sans relancer le benchmark).** À l'origine
mesurée (`2026-06-30T22:00Z`), la couverture v0.2 (`E5-couverture.md`) classe 2 compteurs
de sites connus en `stale_history` : les deux sens du site `100047545`.

| Échantillon mesuré | Cas | Cas sur un compteur périmé | Effet attendu en v0.2 |
|---|---:|---:|---|
| 10, 25 et 50 cas (comparaison séquentiel / lot) | 10 / 25 / 50 | **0** | aucun : mêmes cas, mêmes méthodes, mêmes statuts |
| 112 cas (lot uniquement) | 112 | **2** | ces 2 cas passeraient de « réussi » à `stale_history`, sans calcul |

Les statuts du lot à 112 cas n'avaient pas été conservés (mesure antérieure au journal) :
le tableau ci-dessus constate seulement quels cas seraient touchés.

**Coût du contrôle : non mesuré.** Il compare l'âge de la dernière mesure, déjà calculée
par `history_profile`, à un seuil. Aucun gain ni perte de temps n'est affirmé ; les
temps des §5 restent ceux de la v0.1.

**Statut des éléments de ce rapport.**

| Élément | Statut |
|---|---|
| Temps, mémoire, volumes, cohérence lot / séquentiel (§5) | **mesurés** (v0.1), réels |
| Ordre des méthodes (routage) | provisoire, non validé par E4 |
| Seuil de fraîcheur 168 h (v0.2) | provisoire E5, non validé scientifiquement |
| Effet de la v0.2 sur les échantillons (ci-dessus) | constaté par recoupement des cas, non re-mesuré |
| Gains de cache cités au §7 | non mesurés |

## 13. Mise à jour : routage v0.3 (ordre des références E2)

`e5-routing-v0.3` place `e2-weekly-profile-median` avant `e2-weekly-naive` pour les sites
connus, sur la base de la **preuve E5 provisoire** E5-SELECT-001 (protocole non validé
par le professeur, pas un score officiel E4). Ce changement n'a **pas** été mesuré ici :
les temps du §5 restent ceux de la v0.1, obtenus avec `weekly_naive` comme référence
calculée. La médiane lit jusqu'à quatre semaines au lieu d'une ; son coût par cas n'est
pas mesuré dans ce rapport et aucun gain ni perte de temps n'est affirmé.
