# E5-PARCOURS-001 - Parcours complet de démonstration

> **Données réelles** (`real:hist-20261117`). Routage `e5-routing-v0.3` (**provisoire**, non validé par le professeur ni par E4). Origines de validation uniquement. Aucune observation cible n'est révélée et aucun score n'est calculé.
> Rapport généré par `python -m src.app.workflow` ; ne pas l'éditer à la main.

## Synthèse

| Scénario | Cas | Statut final | Méthode | Source de la prévision | Vérification | Routage seul |
|---|---|---|---|---|---|---|
| R1-site-connu-recent | `coverage-100003096-353242251-20260630T2200` (technical) | `fallback_complete` | e2-weekly-profile-median | `computed_live` | validateur OK, 24/24 h | — |
| R2-site-connu-perime | `coverage-100047545-103047545-20260630T2200` (technical) | `stale_history` | — | `no_method_executed` | non applicable | cohérent |
| R3-nouveau-site-resultat-enregistre | `100042374-109042374_20260630T22_new_site_b24` (e4_case) | `fallback_complete` | e3-chronos2-frozen-precomputed | `saved_result_read_not_recalculated` | validateur OK, 24/24 h | — |
| R4-nouveau-site-erreur-enregistree | `100042374-109042374_20260823T22_new_site_b24` (e4_case) | `data_unavailable` | — | `no_method_executed` | non applicable | **incohérent** → `error` |
| R5-nouveau-site-sans-donnees | `coverage-100049407-353255859-20260630T2200_b168` (technical) | `data_unavailable` | — | `no_method_executed` | non applicable | **incohérent** → `unavailable` |
| R6-nouveau-site-methode-indisponible | `coverage-100042374-109042374-20260630T2200_b168` (technical) | `unavailable` | — | `no_method_executed` | validateur OK, 0/24 h | — |
| R7-compteur-hors-perimetre | `coverage-100003098-101003098-20260630T2200` (technical) | `out_of_scope` | — | `no_method_executed` | non applicable | — |

Sources : `computed_live` = prévision calculée à la demande ; `saved_result_read_not_recalculated` = résultat E3 enregistré, lu sans recalcul ; `no_method_executed` = aucune méthode appelée.

## R1-site-connu-recent — Site connu à historique récent : méthode préférée calculée à la demande

1. **Compteur** `100003096-353242251` : rôle `S_train`, scénario `known_site`, cas `coverage-100003096-353242251-20260630T2200` (technical).
2. **Historique** : 25222 lignes, 25178 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, 23694 h utilisables (minimum 168 h), âge de la dernière mesure 0.0 h (seuil provisoire 168 h).
4. **Couverture** : `supported`, méthodes éligibles : e2-weekly-profile-median, e2-weekly-naive.
5. **Routage** `e5-routing-v0.3` : chaîne e2-mlp → e2-weekly-profile-median → e2-weekly-naive.
6. **Prévision** : e2-weekly-profile-median (`computed_live`).
7. **Vérification** : validateur OK ; 24 horizons True, heures consécutives True, valeurs ≥ 0 True, 24/24 h prévues, 0 laissées vides.
8. **Statut final** `fallback_complete` — raison : `None`.

```text
Routage e5-routing-v0.3 (provisional_not_validated_by_E4).
Historique mesuré utilisable : 23694 h avant la coupure 2026-06-29T22:00:00+00:00.
Dernière mesure publiée 0 h avant la coupure (seuil 168 h, provisional_not_validated).
- e2-mlp écartée sans calcul : not_implemented_upstream:e2_mlp_not_connected_to_predict_24h.
- e2-weekly-profile-median retenue : référence E2 médiane sur 4 semaines, meilleure MAE macro sur la validation (E5-SELECT-001, preuve E5 provisoire, non validée par E4).
```

## R2-site-connu-perime — Site connu dont la dernière mesure est trop ancienne

1. **Compteur** `100047545-103047545` : rôle `S_train`, scénario `known_site`, cas `coverage-100047545-103047545-20260630T2200` (technical).
2. **Historique** : 25222 lignes, 20398 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, 20398 h utilisables (minimum 168 h), âge de la dernière mesure 3119.0 h (seuil provisoire 168 h).
4. **Couverture** : `stale_history`, méthodes éligibles : aucune.
5. **Routage** `e5-routing-v0.3` : chaîne e2-mlp → e2-weekly-profile-median → e2-weekly-naive.
6. **Prévision** : aucune méthode (`no_method_executed`).
7. **Vérification** : non applicable (aucune prévision).
8. **Statut final** `stale_history` — raison : `stale_history:age=3119h,max=168h`.

```text
Données insuffisantes pour toute méthode (stale_history:age=3119h,max=168h) : aucune méthode appelée.
```

## R3-nouveau-site-resultat-enregistre — Nouveau site, cas E4 : résultat E3 enregistré, lu sans recalcul

1. **Compteur** `100042374-109042374` : rôle `S_dev_new`, scénario `new_site`, cas `100042374-109042374_20260630T22_new_site_b24` (e4_case).
2. **Historique** : 25222 lignes, 1652 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, 24 h utilisables (minimum 1 h), âge de la dernière mesure 0.0 h (seuil provisoire 168 h).
4. **Couverture** : `supported`, méthodes éligibles : e3-chronos2-frozen-precomputed.
5. **Routage** `e5-routing-v0.3` : chaîne e3-chronos2-adapted → e3-chronos2-frozen → e3-chronos2-frozen-precomputed.
6. **Prévision** : e3-chronos2-frozen-precomputed (`saved_result_read_not_recalculated`).
7. **Vérification** : validateur OK ; 24 horizons True, heures consécutives True, valeurs ≥ 0 True, 24/24 h prévues, 0 laissées vides.
8. **Statut final** `fallback_complete` — raison : `None`.

```text
Routage e5-routing-v0.3 (provisional_not_validated_by_E4).
Historique mesuré utilisable : 24 h avant la coupure 2026-06-29T22:00:00+00:00.
Dernière mesure publiée 0 h avant la coupure (seuil 168 h, provisional_not_validated).
- e3-chronos2-adapted écartée sans calcul : not_implemented_upstream:e3_adaptation_not_implemented.
- e3-chronos2-frozen écartée sans calcul : dependency_missing:chronos.
- e3-chronos2-frozen-precomputed retenue : même méthode E3 gelée, lue dans les résultats enregistrés (non recalculée).
```

## R4-nouveau-site-erreur-enregistree — Nouveau site, cas E4 sans mesure dans le support : erreur E3 enregistrée

1. **Compteur** `100042374-109042374` : rôle `S_dev_new`, scénario `new_site`, cas `100042374-109042374_20260823T22_new_site_b24` (e4_case).
2. **Historique** : 25222 lignes, 1652 mesures publiées.
3. **Données** : coupure `2026-08-22T22:00:00+00:00`, 0 h utilisables (minimum 1 h), âge de la dernière mesure None h (seuil provisoire 168 h).
4. **Couverture** : `data_unavailable`, méthodes éligibles : aucune.
5. **Routage** `e5-routing-v0.3` : chaîne e3-chronos2-adapted → e3-chronos2-frozen → e3-chronos2-frozen-precomputed.
6. **Prévision** : aucune méthode (`no_method_executed`).
7. **Vérification** : non applicable (aucune prévision).
8. **Statut final** `data_unavailable` — raison : `no_measured_history_before_local_support`.

```text
Données insuffisantes pour toute méthode (no_measured_history_before_local_support) : aucune méthode appelée.
```

> **Incohérence documentée** : option a, non corrigée : la couverture refuse ce cas (data_unavailable), mais le routage seul, utilisé par batch, juge encore éligible e3-chronos2-frozen-precomputed et l'appelle, faute de contrôle d'historique pour les résultats enregistrés. Résultat du routage seul : `error` (`no_complete_result:ValueError: 100042374-109042374_20260823T22_new_site_b24 : aucune mesure publiée dans le support local.`).

## R5-nouveau-site-sans-donnees — Nouveau site sans aucune mesure dans le support local

1. **Compteur** `100049407-353255859` : rôle `S_test_new`, scénario `new_site`, cas `coverage-100049407-353255859-20260630T2200_b168` (technical).
2. **Historique** : 25222 lignes, 0 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, 0 h utilisables (minimum 1 h), âge de la dernière mesure None h (seuil provisoire 168 h).
4. **Couverture** : `data_unavailable`, méthodes éligibles : aucune.
5. **Routage** `e5-routing-v0.3` : chaîne e3-chronos2-adapted → e3-chronos2-frozen → e3-chronos2-frozen-precomputed.
6. **Prévision** : aucune méthode (`no_method_executed`).
7. **Vérification** : non applicable (aucune prévision).
8. **Statut final** `data_unavailable` — raison : `no_measured_history_before_local_support`.

```text
Données insuffisantes pour toute méthode (no_measured_history_before_local_support) : aucune méthode appelée.
```

> **Incohérence documentée** : option a, non corrigée : la couverture refuse ce cas (data_unavailable), mais le routage seul, utilisé par batch, juge encore éligible e3-chronos2-frozen-precomputed et l'appelle, faute de contrôle d'historique pour les résultats enregistrés. Résultat du routage seul : `unavailable` (`no_complete_result:no_precomputed_result:coverage-100049407-353255859-20260630T2200_b168`).

## R6-nouveau-site-methode-indisponible — Nouveau site, cas technique : aucune méthode exécutable ici

1. **Compteur** `100042374-109042374` : rôle `S_dev_new`, scénario `new_site`, cas `coverage-100042374-109042374-20260630T2200_b168` (technical).
2. **Historique** : 25222 lignes, 1652 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, 168 h utilisables (minimum 1 h), âge de la dernière mesure 0.0 h (seuil provisoire 168 h).
4. **Couverture** : `supported`, méthodes éligibles : e3-chronos2-frozen-precomputed.
5. **Routage** `e5-routing-v0.3` : chaîne e3-chronos2-adapted → e3-chronos2-frozen → e3-chronos2-frozen-precomputed.
6. **Prévision** : aucune méthode (`no_method_executed`).
7. **Vérification** : validateur OK ; 24 horizons True, heures consécutives True, valeurs ≥ 0 True, 0/24 h prévues, 24 laissées vides.
8. **Statut final** `unavailable` — raison : `no_complete_result:no_precomputed_result:coverage-100042374-109042374-20260630T2200_b168`.

```text
Routage e5-routing-v0.3 (provisional_not_validated_by_E4).
Historique mesuré utilisable : 168 h avant la coupure 2026-06-29T22:00:00+00:00.
Dernière mesure publiée 0 h avant la coupure (seuil 168 h, provisional_not_validated).
- e3-chronos2-adapted écartée sans calcul : not_implemented_upstream:e3_adaptation_not_implemented.
- e3-chronos2-frozen écartée sans calcul : dependency_missing:chronos.
- e3-chronos2-frozen-precomputed essayée, résultat incomplet : unavailable:no_precomputed_result:coverage-100042374-109042374-20260630T2200_b168.
Aucune méthode éligible : aucune prévision n'est produite.
```

## R7-compteur-hors-perimetre — Compteur inventorié mais exclu par E1

1. **Compteur** `100003098-101003098` : rôle `none`, scénario `None`, cas `coverage-100003098-101003098-20260630T2200` (technical).
2. **Historique** : 25222 lignes, 24611 mesures publiées.
3. **Données** : coupure `2026-06-29T22:00:00+00:00`, None h utilisables (minimum None h), âge de la dernière mesure None h (seuil provisoire 168 h).
4. **Couverture** : `out_of_scope`, méthodes éligibles : aucune.
5. **Routage** `e5-routing-v0.3` : chaîne —.
6. **Prévision** : aucune méthode (`no_method_executed`).
7. **Vérification** : non applicable (aucune prévision).
8. **Statut final** `out_of_scope` — raison : `site_role=none;selection_status=excluded`.

```text
Compteur inventorié sans scénario de prévision (site_role=none;selection_status=excluded) : aucun calcul.
```

## Limites

- Routage provisoire ; ordre des références appuyé sur une preuve E5 provisoire (E5-SELECT-001), pas sur un score officiel E4.
- Chronos n'est pas installé : les nouveaux sites ne sont servis que par des résultats E3 enregistrés, indexés par cas E4.
- L'incohérence couverture / routage seul est documentée, non corrigée.
