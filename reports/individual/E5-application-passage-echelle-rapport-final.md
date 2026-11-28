# ParisPulse - Rapport individuel final : application et passage à l'échelle

- **Auteur :** Elie Chahoud, responsable E5 de la mission « Application et passage à l'échelle ».
- **Date :** 25/11/2026, intégration le 28/11/2026 (§13). **Branche :** `Team5-elie-passage-echelle`,
  créée depuis `dev` (`18788a3`) ; état initial des §1 à §12 : base `73478fd`.
- **Données réelles :** instantané `hist-20261117`, sauf mention « synthétique ».

> **État documenté.** Les §1 à §12 décrivent l'état du travail individuel E5 au 25/11/2026,
> avant intégration ; ils sont conservés comme état initial. **L'intégration à l'application
> terminée par l'équipe 5 est décrite au §13** (28/11/2026) : modules renommés et adaptés,
> tests d'équivalence avec l'interface et mesures refaites sur `dev`.
>
> **Portée.** Les choix de routage et les seuils sont provisoires : ni le professeur ni
> l'équipe 4 ne les ont validés. Les expériences E5 ne sont pas des résultats officiels
> d'évaluation E4. L'interface Streamlit de l'équipe n'est pas modifiée : la couverture est
> visible dans une application séparée (§13.4). Aucun cache E5 n'est intégré à l'application.
>
> **Journal individuel distinct.** Le journal daté demandé par le sujet existe dans
> `reports/individual/elie-chahoud.md`. Il s'agit d'une **reconstruction rétrospective**,
> commencée le 25/11/2026 et non tenue au fil du projet. Ce rapport ne le remplace pas.

## 1. Contexte, objectifs et périmètre individuel

Le sujet confie à l'équipe 5 la question : « Comment transformer cette étude en outil
utilisable sur le réseau ? », avec pour attendus « parcours complet, orchestration des
calculs, couverture visible et choix justifiés ». Il demande aussi de mesurer l'effet de
l'extension sur l'attente et la mémoire, d'examiner le précalcul et les caches, et de tester
la règle de choix « sur des cas qui n'ont pas servi à la choisir ».

**Périmètre traité :** service d'orchestration, routage, couverture, traitement par lots,
mesures d'échelle, comparaison de méthodes, parcours en ligne de commande et prototypes de
cache. **Hors périmètre de ce travail :** interface et carte, révélation des observations,
export, score officiel, modèles, données et contrats partagés.

Légende employée dans tout le rapport :

| Terme | Sens |
|---|---|
| **Implémenté** | Code présent et testé, appelable en Python ou en ligne de commande |
| **Prototype isolé** | Code d'expérience, appelé par aucun module applicatif |
| **Provisoire** | Choix E5 appliqué mais non validé par E4 ou le professeur |
| **Proposé** | Travail futur, non réalisé |

## 2. Architecture et orchestration

```text
Cas (E4 ou technique) + inventaire et historique (E1)
        |
     workflow ----> coverage ----> routing ----> service ----> E2 à la demande
        |              |              ^             |--------> E3 enregistré (lu)
   vérification     coverage_report   |             '--------> validateur V1
                                    batch <---- benchmark_scale

method_selection ---> service            (expérience, sans routage entre méthodes)
cache_experiment ---> routing, service   (prototype isolé)
```

| Module (`src/app/`) | Rôle | État |
|---|---|---|
| `service.py` (devenu `orchestration.py`, §13) | Catalogue et point d'entrée unique | Implémenté |
| `routing.py` | Éligibilité, choix et replis | Implémenté, règle provisoire |
| `coverage.py`, `coverage_report.py` | Classement du réseau et rapport | Implémentés |
| `batch.py` | Traitement de nombreux cas | Implémenté |
| `workflow.py` | Parcours vérifié et expliqué | Implémenté, ligne de commande |
| `benchmark_scale.py` | Mesures d'échelle | Outil d'expérience |
| `method_selection.py` | E5-SELECT-001 | Outil d'expérience |
| `cache_experiment.py` | E5-CACHE-001 | Prototype isolé |

Principe retenu : appeler les composants des équipes sans réécrire leurs calculs. Une donnée
ou une méthode absente produit un statut et une raison ; une heure non prévue reste vide,
jamais remplacée par zéro.

`v1_app.py` n'importe que `v1_service` ; `streamlit_app.py` et `export.py` sont encore des
gabarits. Le parcours de ce rapport n'est donc **pas accessible depuis l'interface**.

## 3. Service de prévision et catalogue

`request_forecast(case, method_name, history)` vérifie que la méthode existe, convient au
scénario et est disponible, l'appelle, puis fait valider ses 24 horizons par le validateur V1.
Les échecs deviennent des résultats explicites `unavailable` ou `error`.

| Méthode | Équipe | Mode | État sur la machine d'étude |
|---|---|---|---|
| `e2-weekly-naive` | E2 | à la demande | disponible |
| `e2-weekly-profile-median` | E2 | à la demande | disponible |
| `e2-mlp` | E2 | à la demande | non branché à `predict_24h` |
| `e3-chronos2-frozen` | E3 | à la demande | paquet `chronos` absent, jamais exécuté ici |
| `e3-chronos2-frozen-precomputed` | E3 | **enregistré** | disponible si le cas figure dans les fichiers E3 |
| `e3-chronos2-adapted` | E3 | à la demande | non implémenté en amont |
| `e3-timesfm` | E3 | à la demande | non implémenté en amont |

**À la demande et enregistré sont distincts.** Une méthode E2 disponible calcule la
prévision. La méthode E3 enregistrée relit un résultat produit par l'équipe 3 et n'utilise
pas l'historique fourni. Le parcours l'étiquette `saved_result_read_not_recalculated`.

Écart au contrat : `doc/CONTRATS.md` §9 propose `predict(case_id, method_name, use_cache)`
et d'autres fonctions. Le service expose `request_forecast`, sans `use_cache`, et ne couvre
pas toutes ces interfaces proposées.

## 4. Choix de méthode et routage v0.3

| Scénario | Ordre essayé |
|---|---|
| Site connu | `e2-mlp` → `e2-weekly-profile-median` → `e2-weekly-naive` |
| Nouveau site | `e3-chronos2-adapted` → `e3-chronos2-frozen` → `e3-chronos2-frozen-precomputed` |

Une méthode est écartée sans calcul si elle est indisponible, si l'historique est
insuffisant ou trop ancien. La première méthode éligible donnant 24 horizons est retenue ;
sinon la suivante est essayée. Sans résultat complet, le plus complet est renvoyé tel quel.

| Élément | Valeur | Statut |
|---|---|---|
| Minimum E2 | 168 h | déclaré par E2 |
| Minimum E3 | 1 h | provisoire E5, E3 n'en déclare pas |
| Fraîcheur | 168 h | **provisoire E5, non validé scientifiquement** |
| Latence de publication | 24 h | hypothèse de la configuration commune |
| Ordre des références E2 | médiane avant naïve | provisoire, fondé sur E5-SELECT-001 (§7) |

Évolution : v0.1 sert aux mesures d'échelle ; v0.2 ajoute la fraîcheur, car un compteur
arrêté depuis des mois pouvait recevoir une prévision « complète » par repli ; v0.3 inverse
les deux références E2. Pour un résultat E3 enregistré, les contrôles d'historique et de
fraîcheur ne s'appliquent pas : c'est l'origine de l'incohérence I1 (§10).

## 5. Disponibilité, fraîcheur et couverture visible

La couverture sépare : inventorié, présent dans l'historique, mesuré, historique suffisant,
historique récent, méthode éligible, prévision de 24 h réellement produite. L'éligibilité
n'est jamais comptée comme une réussite. Résultats v0.3, identiques pour les trois budgets :

| Origine technique (UTC) | Mesurés / 113 | Récents / 113 | Éligibles / 113 | Prévus 24 h / 113 | Prévus 24 h / 112 (périmètre) |
|---|---:|---:|---:|---:|---:|
| 2026-06-30 22:00 | 102 | 100 | 100 | 95 (84,1 %) | 95 (84,8 %) |
| 2026-08-31 22:00 | 102 | 98 | 98 | 93 (82,3 %) | 93 (83,0 %) |
| 2026-11-12 23:00 | 112 | 107 | 107 | 92 (81,4 %) | 92 (82,1 %) |

**Toutes les prévisions produites concernent des sites connus.** Aucun nouveau site n'est
prévu ici : les résultats E3 sont indexés par cas E4 et ne correspondent pas aux cas
techniques. Le budget local modifie les heures disponibles, mais aucune méthode exécutée
ne les utilise ; aucun compteur ne change de statut selon le budget.

Refus par origine (compteurs) :

| Origine | Périmés | Sans mesure locale | Méthode appelée sans résultat | Hors périmètre |
|---|---:|---:|---:|---:|
| 2026-06-30 | 2 | 10 | 5 | 1 |
| 2026-08-31 | 4 | 10 | 5 | 1 |
| 2026-11-12 | 5 | 0 | 15 | 1 |

`coverage.csv` contient 429 cas : 280 `fallback_complete`, 75 `unavailable`,
60 `data_unavailable`, 11 `stale_history`, 3 `out_of_scope`. Les âges des compteurs périmés
vont de 404 à 6 360 h.

Limites : origines techniques et non cas E4 ; les deux dernières sont postérieures à la
validation et décrivent la disponibilité, sans score. `out_of_scope`, `stale_history`,
`unavailable` et `no_available_method` sont des ajouts E5 au contrat ; leur correspondance
reste une proposition à soumettre à E4.

## 6. Traitement par lots et passage à l'échelle

`batch.run_batch` isole chaque échec et conserve l'ordre, le statut et la prévision de chaque
cas. E5-SCALE-001 compare la relecture de `counts.csv` (414 Mo) à chaque cas avec une lecture
unique. **Conditions : routage v0.1, référence `weekly_naive`, une machine, une origine de
validation, processus neuf par mesure, 2 ou 3 répétitions propres.**

| Cas | Séquentiel, médiane [min–max] | Lot, médiane [min–max] | Rapport | Pic mémoire séq. / lot |
|---:|---:|---:|---:|---:|
| 10 | 35,53 s [35,42–35,64] | 8,96 s [8,77–9,16] | 4,0× | 170,5 / 675 Mo |
| 25 | 100,40 s [90,65–110,16] | 9,65 s [9,65–9,87] | 10,4× | 172 / 676 Mo |
| 50 | 281,84 s [199,62–364,05] | 10,78 s [10,68–10,87] | 26,1× | 173,9 / 675 Mo |
| 112 | non mesuré | 14,18 s [14,08–14,27] | non affirmé | – / 675 Mo |

- Sur une mesure détaillée à 25 cas, la lecture prend 8,19 s sur 9,70 s (84 %).
- À 25 cas, les 600 lignes comparées sont identiques entre les deux modes.
- Le lot consomme environ quatre fois plus de mémoire.
- Deux mesures perturbées sont conservées mais exclues : séquentiel 25 cas (148,89 s) et
  lot 112 cas (19,38 s).
- La variance du séquentiel à 50 cas est inexpliquée. Aucune veille n'est enregistrée
  pendant la mesure de 364 s.
- Le détail (statuts, volumes) manque pour les mesures de lot antérieures au journal. Le
  manifeste ne contient pas d'empreinte de l'instantané.

**Décision :** lot pour un traitement de 10 cas ou plus ; chargement par compteur pour
l'interactif. L'équilibre annoncé à 1–2 cas n'est pas établi : une seule mesure, non
répétée et hors des preuves déposées (I7). Ces temps ne
sont pas ceux de v0.3 ni de Chronos-2 à la demande.

## 7. Comparaison de méthodes : E5-SELECT-001

> **Preuve E5 provisoire**, obtenue avec un protocole « proposé » ; pas un score officiel E4.

Le plan indique une pré-inscription : 6 014 cas E4 de validation (juillet–août 2026), sites
connus, empreintes contrôlées, aucun cas de test. La médiane n'est préférée que si la
différence moyenne de MAE et la borne haute de son intervalle à 95 % sont négatives.

| Méthode | MAE macro | RMSE | Biais | Cas avec repli |
|---|---:|---:|---:|---:|
| `e2-weekly-naive` | 29,75 | 53,67 | +2,15 | 628 |
| `e2-weekly-profile-median` | 27,01 | 47,02 | +8,15 | 204 |

Différence : **−2,73 vélos/h, IC 95 % [−3,22 ; −2,29]**, sur 95 compteurs évaluables parmi 97
et 133 624 heures. La médiane est meilleure sur 91 compteurs. Sans les cas périmés
(5 758 cas), la conclusion est inchangée. Elle perd sur 4 compteurs et aux horizons 9 et 10,
et **surestime davantage** : son biais est environ quatre fois plus élevé.

La règle désigne la médiane, d'où v0.3 dans une étape séparée. Limites : un seul été, score
calculé par le code V1 et non par E4, et routage v0.2 au moment du calcul (sans effet : chaque
méthode était appelée seule).

Écarts consignés : ajout, avant calcul, du retrait de 203 513 lignes postérieures à la
validation ; essai à blanc ; lancement prématuré interrompu vers 500 cas, sans score agrégé,
affiché ni écrit selon la fiche.

**Manque important :** la règle v0.3 n'a pas été testée sur des cas indépendants de ceux qui
ont servi à la choisir, ce que demande le sujet.

## 8. Parcours de bout en bout : E5-PARCOURS-001

Le parcours enchaîne compteur, historique, contrôle des données, couverture, routage,
prévision, vérification et explication. Il s'arrête avant la révélation et le score.

| Scénario | Statut final | Source | Horizons | Observation |
|---|---|---|---:|---|
| R1 site connu récent | `fallback_complete` | calcul à la demande (E2 médiane) | 24 | MLP non branché |
| R2 site connu périmé | `stale_history` | aucune | – | dernière mesure à 3 119 h |
| R3 nouveau site, cas E4 | `fallback_complete` | **résultat E3 enregistré** | 24 | lu, non recalculé |
| R4 erreur E3 enregistrée | `data_unavailable` | aucune | – | routage seul : `error` (I1) |
| R5 nouveau site sans donnée | `data_unavailable` | aucune | – | routage seul : `unavailable` (I1) |
| R6 méthode indisponible | `unavailable` | aucune retenue | 0 | formulation trompeuse (I2) |
| R7 hors périmètre | `out_of_scope` | aucune | – | exclusion visible |

Deux scénarios sur sept produisent une prévision, dont un seul par calcul à la demande. Les
cinq autres montrent des refus ou des échecs. Il s'agit d'exemples choisis et non d'un
échantillon représentatif. Toutes les origines sont en validation.

## 9. Expérience de cache : E5-CACHE-001

**Prototypes isolés.** C1 : historique par compteur ; C2 : prévision routée ; C3 : index des
résultats E3. Règle annoncée : chaud ≤ 50 % du froid, sorties identiques et tests
d'invalidation réussis.

**Première exécution (24/11), invalide et conservée.** Arrêtée avant les contrôles et toute
mesure froid/chaud. `build_c2` y vaut 7 248 s : le journal Windows indique une veille de
20:06:03 à 22:06:40. **Relance approuvée (25/11), complète :** 43 exécutions en 140 s, sans
veille enregistrée ; un premier lancement avait échoué avant de démarrer l'expérience.

| Couche, scénario | Froid (médiane) | Chaud (médiane) | Chaud / froid |
|---|---:|---:|---:|
| C1, un compteur (S1) | 3,497 s | 0,0025 s | 0,07 % |
| C2, même cas (S2) | 0,121 s | 0,0116 s | 9,6 % |
| C1, 25 cas (S3) | 9,313 s | 1,788 s | 19,2 % |
| C2, 25 cas (S3) | 9,313 s | 0,248 s | 2,7 % |
| C3, 15 cas (S4) | 0,925 s | 0,095 s | 10,3 % |

Construction et disque : C1 8,29 s et 110,1 Mo ; C2 2,67 s pour 25 entrées, calcul compris,
et 0,1 Mo ; C3 0,19 s et 2,6 Mo. Sorties identiques : S1 (prévision), 25/25 cas S3, dont celui
de S2, et 15/15 cas S4. **Les trois couches satisfont la règle annoncée ; cela n'autorise pas
leur intégration.**

Limites de C2 et de la mesure :

- L'empreinte de l'instantané est **lue** dans un fichier de contexte, pas recalculée. Vérifier
  `counts.csv` (414 Mo) à chaque requête n'est pas chronométré et pourrait annuler le gain S2.
- La clé contient désormais l'empreinte des prévisions E3 enregistrées et des modèles, mais
  **pas celle du code E2/E3** : un calcul modifié sans nouvelle version du routage pourrait
  servir un résultat périmé.
- `context_version` valait `None`.
- Le point d'équilibre « 0 » de C2 vient d'une valeur bornée à zéro : non interprétable.
- Le cache disque de Windows n'est pas vidé ; une machine, une origine, 25 cas.

Écarts au plan : ajout de l'empreinte à la clé, garde-fou de durée renforcé, chemin personnel
masqué dans le manifeste de la première exécution. La fiche les détaille.

## 10. Limites et incohérences non résolues

| N° | Constat | État |
|---|---|---|
| I1 | Pour R4 et R5, la couverture refuse (`data_unavailable`) mais le routage seul, utilisé par `batch`, appelle la méthode E3 enregistrée et renvoie `error` ou `unavailable` | **Non corrigé** |
| I2 | R6 affiche « aucune méthode éligible » et `no_method_executed`, alors qu'une méthode éligible a été essayée | Non corrigé |
| I3 | Tout site connu complet est `fallback_complete`, car `e2-mlp` est indisponible | Non corrigé |
| I4 | Durée de couverture de 2 373 s : veille Windows de 18:57:46 à 19:36:24 (environ 2 318 s) ; inutilisable comme temps de calcul | Effectifs non concernés |
| I5 | `E5-couverture.md` dit l'ordre « pas encore fondé sur des scores », alors que v0.3 s'appuie sur E5-SELECT-001 ; texte fixé dans le code | Non corrigé |
| I6 | `E5-scalabilite.md` §7–8 (aucun cache mesuré) est dépassé par E5-CACHE-001 | Fiche conservée |
| I7 | Mesure unique à 2 cas : 7,1741 s (séquentiel) et 8,4398 s (lot) figurent dans le journal de session du 24/11, hors dépôt, et sont absentes des preuves déposées | Non répétée ; équilibre à 2 cas **non établi** |
| I8 | `E5-selection/manifest.json` contenait un chemin personnel Windows | Masqué en `<errors-out>` le 28/11/2026 (E5-SELECT-001, écart 4) ; reste de la preuve inchangé |
| I9 | Point d'équilibre C2 à 0 dans `summary.json` | Non interprétable |
| I10 | Accord variable de « responsable » dans les fiches antérieures ; ici « responsable E5 » | Fiches conservées |
| I11 | Médiane séquentielle à 25 cas : 100,41 s dans `E5-scalabilite.md`, 100,4049 s dans les mesures, soit 100,40 s | Fiche conservée ; valeur des mesures reprise au §6 |

Autres limites :

- **Validation :** protocole « proposé », aucun retour de partenaire ni preuve d'usage.
- **Versions :** les manifestes n'enregistrent ni commit ni empreinte du code, et le code E5
  n'est pas commité. Les empreintes en annexe décrivent l'état audité, pas nécessairement
  celui de chaque mesure.
- **Veille :** les événements cités viennent du journal Windows, non conservé dans le dépôt.
- **Références Git :** lors de l'audit, les références locales de `Team2`, `Team3`, `Team4`
  et `Team5-fiabilité` différaient du dépôt distant. L'empreinte des cas E4 locaux
  correspond à celle utilisée ; leurs versions plus récentes n'ont pas été examinées.
- **Tests :** 156 tests E5 réussis ; 379 tests réussis dans le dépôt hors
  `test_known_neural.py` et `test_known_neural_fit.py`, non chargeables sans `torch`.
- **Recalcul :** l'audit a recalculé agrégats et intervalles depuis les fichiers conservés ;
  les prévisions de sélection, la couverture, le parcours et les mesures d'échelle n'ont
  pas été relancés.

## 11. Conditions d'intégration et améliorations proposées

Rien dans ce tableau n'est réalisé. Les adaptations d'interface attendent la phase
d'intégration (§13) ; aucun fichier d'un autre membre n'est modifié d'ici là.

| Priorité | Action | Avec |
|---|---|---|
| 1 | Valider le protocole, l'ordre, la fraîcheur et les statuts | E4, professeur |
| 2 | Tester v0.3 sur des cas réservés | E4 |
| 3 | Résoudre I1 à une règle commune, puis I2, I3 et I5 | E3, E4 |
| 4 | Aligner `request_forecast` et le contrat §9 | toutes les équipes |
| 5 | Brancher le parcours à l'interface, à la révélation et à l'export | autres membres E5, E4 |
| 6 | Brancher MLP et Chronos-2, puis mesurer leur coût et leur couverture | E2, E3 |
| 7 | C2 : empreinte du code, version du contexte, contrôle chronométré de l'instantané | E2, E3 |
| 8 | Envisager C1 pour l'interactif, après choix du stockage et de l'invalidation | E1 |
| 9 | Refaire les mesures d'échelle et de couverture sous v0.3, sans veille, versions enregistrées | – |
| 10 | Vérifier les divergences avec le dépôt distant avant toute publication | – |

## 12. Conclusion et contribution individuelle

Le travail fournit une chaîne implémentée, testée et explicable, du cas à une prévision de
24 h vérifiée ou à un refus motivé. Elle est utilisable en Python et en ligne de commande.
Selon l'origine, 92 à 95 compteurs sur 113 reçoivent une prévision, uniquement des sites
connus. La lecture unique et l'historique en cache réduisent nettement l'attente mesurée.
L'intégration à l'application de l'équipe 5 est en attente, et les choix restent à valider.

**Contribution d'Elie Chahoud (E5) :** service d'orchestration, routage, analyse de
couverture, traitement par lots, mesures d'échelle, expérience de sélection, démonstration
du parcours et expérience isolée de cache.

| Critère individuel | Éléments présentés | Manques |
|---|---|---|
| Question et protocole | Règles annoncées avant mesure (§7, §9) | Protocole commun non validé |
| Expérience et contrôles | Empreintes, sorties identiques, tests, écarts consignés | Pas de test indépendant de v0.3 |
| Analyse critique et adaptation | Biais, v0.1 → v0.3, première mesure de cache rejetée | I1 à I3 non corrigés |
| Transmission et usage vérifié | Commandes, preuves, limites | **Aucun usage par un partenaire ; journal rétrospectif, non tenu au fil du projet** |

**Travaux d'autrui :**

- **E1 :** données, inventaire, instantané et rôles de sites.
- **E2 :** références hebdomadaires, MLP, chargeur d'historique et minimum déclaré.
- **E3 :** méthodes et prévisions Chronos-2 enregistrées.
- **E4 :** cas `proto-v1`, manifeste et cadre d'évaluation.
- **Autres membres E5 :** base V1 (`v1_app.py`, `v1_service.py`, commit de SandraOubakouk),
  réutilisée pour la lecture, la validation et l'erreur locale ; outils de validation CSV
  décrits dans le rapport de Giovanni, non utilisés ici.

Les contrats, données et modèles restent la propriété de leurs équipes.

**Outils d'IA :** Claude Code et l'assistance IA ont été utilisés comme outils de
développement et d'analyse, notamment pour le code et les tests, l'exécution des expériences,
l'audit et la rédaction de ce rapport. Ils ne sont ni auteurs ni propriétaires du projet.

**Journal individuel :** `elie-chahoud.md`, reconstruction rétrospective ; dates J1–J3, période 10–24/11 et retours de partenaires à compléter.

## 13. Intégration finale avec les travaux de l'équipe 5

Phase réalisée le 28/11/2026, après l'achèvement de l'application par les autres membres.
Règle suivie : **aucun fichier d'un autre membre ou d'une autre équipe n'est modifié** ; seuls
mes modules E5 sont adaptés. Les §1 à §12 restent l'état initial.

### 13.1 Périmètre et versions intégrées

- **Base :** `dev` au commit `18788a3` (216 commits depuis `73478fd`), branche personnelle
  `Team5-elie-passage-echelle`. Le travail de fiabilité de Rachad (`Team5-fiabilité`, non
  fusionné dans `dev`) n'est pas intégré.
- **Composants réutilisés, sans modification :** interface `streamlit_app.py` et
  `service.py` (Sandra Oubakouk, Emmanuelle Nguyen), évaluation E4 (Giovanni, Sandra Oubakouk), modèles E2
  (`predict_24h` : références, HGB, MLP) et E3 (Chronos-2 gelé et adapté, archives).
- **Environnement :** groupe `dl` installé (`uv sync --locked --group dev --group dl`), car
  `dev` importe PyTorch au chargement des modèles E3 ; instantané E1 extrait à la racine
  (`livraison/hist-20261117.zip`, comme `./run.sh demo`).

### 13.2 Adaptations d'interface

| Écart constaté | Adaptation (fichiers E5 seulement) |
|---|---|
| `src/app/service.py` existe désormais sur `dev` avec une autre API (interface) | Mon module est renommé `orchestration.py` ; `service.py` de l'équipe est conservé tel quel |
| Adaptateurs E2/E3 sans délai de publication ni budget local | Historique filtré par `service.published_history`, validation par `service.validate_forecast` |
| Lecture des archives E3 par ordre de fichier : sur `dev`, 7 archives, le cas « gelé » aurait reçu « adapté v1 » | `saved_forecast` sélectionne par `method_run_id` via `service.archived_forecasts` |
| Catalogue périmé (MLP, adaptation « non implémentés », pas de HGB) | Ajout de `e2-hgb`, `e2-mlp-a`, `e2-mlp-b` (identifiants de `service.MLP_MODEL_IDS`), Chronos-2 adapté à la demande et archivé, TimesFM archivé |
| `MIN_HISTORY_HOURS` retiré de `baseline.py` par E2 (`857ef58`) | Minimum dérivé de `baseline.SEASONAL_LAG` (168 h) dans `routing.py` |
| HGB/MLP sans `context.csv` : échec pendant le calcul | Méthode écartée avant calcul, raison `input_missing:context.csv:<instantané>` |

**Routage v0.4 (provisoire, non validé par E4) :** sites connus `e2-hgb` → médiane 4 semaines
→ J-7 (HGB : choix par défaut d'E2 et de l'interface) ; nouveaux sites Chronos-2 adapté v2 →
gelé (à la demande) → mêmes méthodes archivées (adaptation v2 : choix d'E3). Les MLP et
TimesFM restent au catalogue, hors chaîne par défaut.

Positionnement : `service.py` sert **un cas à la fois** à l'utilisateur de l'interface ;
`orchestration`, `routing`, `coverage` et `batch` traitent **le réseau et les lots** avec les
mêmes moteurs, les mêmes filtres et le même validateur.

### 13.3 Tests d'intégration

| Test | Résultat |
|---|---|
| Suite complète du dépôt (équipes et E5) | 740 réussis, 0 échec, 1 sauté (test qui ne s'exécute que si Chronos n'est pas installé) |
| `test_app_integration_dev.py` (données réelles) : HGB, MLP A, archives adapté/gelé, Chronos-2 à la demande | Prévisions **identiques** à celles de l'interface pour le même cas avec HGB, MLP A et les archives ; pour Chronos-2 à la demande, égales à une tolérance absolue de 1e-6 près |
| Archives : deux méthodes pour un même cas | Chaque méthode reçoit son propre `method_run_id` |
| Délai de publication | Aucune mesure postérieure à `origine − 24 h` transmise à E2 |
| Compteur arrêté « 39 quai François Mauriac » au 31/08 (signalé, non résolu : `src/app/README.md` §8 sur `dev`) | Refusé : `stale_history`, 1320 h. Appelée directement, hors interface, la fonction `service.calculate_hgb` renvoie 24 h prévues ; dans l'interface, cette date est désactivée (`src/app/README.md` §8) |
| Vue de couverture (`streamlit.testing`) | Rendu sans exception |

Aucun usage par un partenaire n'est documenté.

### 13.4 Comportement final

- **Couverture visible :** `src/app/coverage_app.py`, application séparée (l'interface
  principale n'est pas la mienne) : entonnoir de couverture, statut par scénario, carte,
  raisons de refus, détail par compteur et provenance.
  `uv run --locked --group dl python -m streamlit run src/app/coverage_app.py`
- **Parcours refait sur `dev`** (`E5-workflow-demo-dev/`) : R1 site connu → HGB complet ;
  R2 compteur périmé → refus `stale_history` ; R3 et R6 → Chronos-2 adapté calculé à la
  demande ; R4, R5 → `data_unavailable` ; R7 → hors périmètre. Avec le groupe `dl`, les
  situations « résultat enregistré » (R3) et « méthode indisponible » (R6) ne se produisent
  plus sur ces cas ; elles restent couvertes par les tests synthétiques.
- La révélation des observations et l'export restent ceux de l'interface de l'équipe.

### 13.5 Mesures mises à jour

Couverture du réseau (`E5-couverture-dev/`), 113 compteurs, budget local 168 h :

| Origine | Complets avant (v0.3) | Complets après (v0.4) | dont nouveaux sites |
|---|---:|---:|---:|
| 30/06/2026 | 95 | 100 | 0 → 5 |
| 31/08/2026 | 93 | 98 | 0 → 5 |
| 12/11/2026 | 92 | 107 | 0 → 15 |

Sur les 429 cas : `unavailable` 75 → 0 ; les 280 cas de sites connus passent de
`fallback_complete` (médiane, MLP non branché) à `complete` (HGB) ; `data_unavailable` (60),
`stale_history` (11) et hors périmètre (3) sont inchangés. Durée enregistrée dans le
manifeste : 235,4 s ; l'absence de mise en veille pendant ce calcul **n'a pas été vérifiée**.
À l'état initial : 2 373 s, dont environ 2 318 s de veille (I4). Origines techniques, pas des
cas E4. L'origine du 12/11/2026 (heures cibles le 13/11) se situe dans la période de test
final déclarée (01/10–14/11/2026, `config/project.yaml`), pour tous les compteurs : les
prévisions de cette origine, dont celles des 10 sites `S_test_new`, ont été produites
pendant la période de test, sans révéler les observations ni calculer de scores.

Non refaits : E5-SELECT-001 et E5-CACHE-001 comparent des méthodes fixes ; leurs mesures
restent celles de `73478fd`. Les mesures d'échelle (§6) n'ont pas été relancées avec HGB.

### 13.6 Incohérences, validations et bilan

| N° | Suivi |
|---|---|
| I1 | **Toujours présent et observé** sur `dev` : pour R4 et R5, la couverture refuse (`data_unavailable`) alors que le routage seul renvoie `error` (R4) ou `unavailable` (R5) ; non corrigé |
| I2 | Sans objet avec le groupe `dl` (R6 calcule Chronos-2) ; inchangé sans `dl` |
| I3 | **Résolu** : HGB branché, sites connus `complete` |
| I4 | Nouvelle couverture : 235,4 s enregistrées ; absence de mise en veille non vérifiée, donc I4 n'est pas formellement clos |
| I5 | Ordre v0.4 justifié par les choix d'E2 et d'E3 (`ROUTING_EVIDENCE`), toujours sans score E4 |
| I8 | Chemin personnel masqué dans `E5-selection/manifest.json` (avant publication) |
| I6, I7, I9–I11 | Inchangés |

Validations toujours manquantes : protocole (`validated_at: null`), ordre et seuils par E4
et le professeur, test sur `S_test_new` après gel.

## Annexe A - Affirmations et preuves

| Sujet | Preuve (depuis `reports/experiments/`) |
|---|---|
| Couverture (§5) | `E5-couverture.md`, `E5-couverture/` (CSV, manifeste) |
| Échelle (§6) | `E5-scalabilite.md`, `E5-scalabilite-mesures.json`, journal, log |
| Sélection (§7) | `E5-SELECT-001.md`, `E5-selection/` (CSV, manifeste) |
| Parcours (§8) | `E5-workflow-demo.md`, `E5-workflow-demo/` (JSON R1–R7, manifeste) |
| Cache (§9) | `E5-CACHE-001.md`, `E5-cache/` (invalide), `E5-cache-rerun/` (valide) |
| Veilles (§9, I4) | journal Windows consulté pendant l'audit ; non archivé |
| Intégration (§13) | `E5-couverture-dev/`, `E5-couverture-dev.md`, `E5-workflow-demo-dev/`, `tests/test_app_integration_dev.py` |
| Code et tests | `src/app/`, `tests/test_app_*.py` |

## Annexe B - Reproduction

Les commandes complètes figurent dans les manifestes de couverture, sélection, parcours et
cache, et dans la docstring de `benchmark_scale.py`. Tests E5, sous Windows :

```powershell
.venv\Scripts\python.exe -m pytest -q (Get-ChildItem tests\test_app_*.py).FullName
```

## Annexe C - Empreintes du code audité

SHA-256, 16 premiers caractères. État intégré au 28/11/2026 (à l'état initial du 25/11,
`service.py`, renommé depuis en `orchestration.py`, avait l'empreinte `13f3a33e3cf9b921`) :

| Fichier | Empreinte |
|---|---|
| `orchestration.py` | `9aced95b7aeacdbd` |
| `routing.py` | `8a588981f4ebf900` |
| `coverage.py` | `2f82e3a1ade96079` |
| `coverage_report.py` | `ed308a283263923c` |
| `coverage_app.py` | `61d52e9b08830915` |
| `batch.py` | `98f0e4d002a05c6e` |
| `benchmark_scale.py` | `d366665d12d4bdec` |
| `method_selection.py` | `bb4e54453f726405` |
| `workflow.py` | `e7f0d858e461b1c7` |
| `cache_experiment.py` | `1b5d99480f6e0698` |
