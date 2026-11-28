# E5-COUV-001 - Couverture reproductible du réseau

> **Données réelles** (`real:hist-20261117`) : instantané `hist-20261117` (113 compteurs inventoriés). Origines **techniques** choisies par E5 : ce ne sont pas des cas officiels E4 et aucun score n'est calculé.
> Rapport généré par `python -m src.app.coverage_report` ; ne pas l'éditer à la main.

## Paramètres

| Paramètre | Valeur |
|---|---|
| Routage | `e5-routing-v0.4` (provisional_not_validated_by_E4) |
| Seuil de fraîcheur | 168 h (provisional_not_validated) |
| Latence de publication simulée | 24 h |
| Budgets locaux (nouveaux sites) | 24, 72, 168 h |
| Prévisions calculées | oui |
| Origines | 2026-06-30T22:00:00+00:00, 2026-08-31T22:00:00+00:00, 2026-11-12T23:00:00+00:00 |
| Empreinte `counts.csv` | `6bd3039dc68a62eb…` |

## Méthode

- Chaque compteur inventorié est classé par niveaux successifs : inventorié → présent dans l'historique → au moins une mesure publiée avant la coupure → historique suffisant (seuils déclarés par E2/E3) → historique **récent** (seuil provisoire) → au moins une méthode éligible → prévision de 24 h **réellement calculée**. L'éligibilité n'est jamais comptée comme un succès.
- Sites connus et compteurs hors périmètre : évalués une fois par origine (budget sans objet). Nouveaux sites : évalués pour chaque budget local. Chaque vue (origine × budget) contient tous les compteurs inventoriés.
- Deux dénominateurs : **inventaire complet** et **compteurs dans le périmètre** (dotés d'un scénario). Aucun compteur n'est retiré : les compteurs hors périmètre restent comptés dans l'inventaire et apparaissent dans les raisons.
- Statuts hors liste du contrat (ajouts E5) : `out_of_scope`, `stale_history`.

## Résultats par origine

### Origine 2026-06-30T22:00:00+00:00

| Indicateur | Dénominateur | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|
| `inventoried` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `in_history` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `measured_history` | inventaire | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) |
| `sufficient_history` | inventaire | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) |
| `fresh_history` | inventaire | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) |
| `method_eligible` | inventaire | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) |
| `method_eligible_on_demand` | inventaire | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) |
| `forecast_complete` | inventaire | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) | 100 / 113 (88.5 %) |
| `forecast_complete_among_eligible` | éligibles | 100 / 100 (100.0 %) | 100 / 100 (100.0 %) | 100 / 100 (100.0 %) |
| `inventoried` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `in_history` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `measured_history` | périmètre | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) |
| `sufficient_history` | périmètre | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) |
| `fresh_history` | périmètre | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) |
| `method_eligible` | périmètre | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) |
| `method_eligible_on_demand` | périmètre | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) |
| `forecast_complete` | périmètre | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) | 100 / 112 (89.3 %) |

Compteurs non couverts (statut, scénario, raison) :

| Statut | Scénario | Raison | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|---|
| `data_unavailable` | new_site | `no_measured_history_before_local_support` | 10 | 10 | 10 |
| `out_of_scope` | none | `selection_status=excluded;site_role=none` | 1 | 1 | 1 |
| `stale_history` | known_site | `stale_history` | 2 | 2 | 2 |

### Origine 2026-08-31T22:00:00+00:00

| Indicateur | Dénominateur | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|
| `inventoried` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `in_history` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `measured_history` | inventaire | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) |
| `sufficient_history` | inventaire | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) | 102 / 113 (90.3 %) |
| `fresh_history` | inventaire | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) |
| `method_eligible` | inventaire | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) |
| `method_eligible_on_demand` | inventaire | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) |
| `forecast_complete` | inventaire | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) | 98 / 113 (86.7 %) |
| `forecast_complete_among_eligible` | éligibles | 98 / 98 (100.0 %) | 98 / 98 (100.0 %) | 98 / 98 (100.0 %) |
| `inventoried` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `in_history` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `measured_history` | périmètre | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) |
| `sufficient_history` | périmètre | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) | 102 / 112 (91.1 %) |
| `fresh_history` | périmètre | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) |
| `method_eligible` | périmètre | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) |
| `method_eligible_on_demand` | périmètre | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) |
| `forecast_complete` | périmètre | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) | 98 / 112 (87.5 %) |

Compteurs non couverts (statut, scénario, raison) :

| Statut | Scénario | Raison | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|---|
| `data_unavailable` | new_site | `no_measured_history_before_local_support` | 10 | 10 | 10 |
| `out_of_scope` | none | `selection_status=excluded;site_role=none` | 1 | 1 | 1 |
| `stale_history` | known_site | `stale_history` | 4 | 4 | 4 |

### Origine 2026-11-12T23:00:00+00:00

| Indicateur | Dénominateur | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|
| `inventoried` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `in_history` | inventaire | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) | 113 / 113 (100.0 %) |
| `measured_history` | inventaire | 112 / 113 (99.1 %) | 112 / 113 (99.1 %) | 112 / 113 (99.1 %) |
| `sufficient_history` | inventaire | 112 / 113 (99.1 %) | 112 / 113 (99.1 %) | 112 / 113 (99.1 %) |
| `fresh_history` | inventaire | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) |
| `method_eligible` | inventaire | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) |
| `method_eligible_on_demand` | inventaire | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) |
| `forecast_complete` | inventaire | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) | 107 / 113 (94.7 %) |
| `forecast_complete_among_eligible` | éligibles | 107 / 107 (100.0 %) | 107 / 107 (100.0 %) | 107 / 107 (100.0 %) |
| `inventoried` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `in_history` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `measured_history` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `sufficient_history` | périmètre | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) | 112 / 112 (100.0 %) |
| `fresh_history` | périmètre | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) |
| `method_eligible` | périmètre | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) |
| `method_eligible_on_demand` | périmètre | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) |
| `forecast_complete` | périmètre | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) | 107 / 112 (95.5 %) |

Compteurs non couverts (statut, scénario, raison) :

| Statut | Scénario | Raison | budget 24 h | budget 72 h | budget 168 h |
|---|---|---|---|---|---|
| `out_of_scope` | none | `selection_status=excluded;site_role=none` | 1 | 1 | 1 |
| `stale_history` | known_site | `stale_history` | 5 | 5 | 5 |

## Fichier contractuel `coverage.csv`

429 lignes (une par cas technique), colonnes exactes du gabarit `doc/templates/coverage.csv`. Répartition des statuts :

| Statut | Cas |
|---|---:|
| `complete` | 355 |
| `data_unavailable` | 60 |
| `out_of_scope` | 3 |
| `stale_history` | 11 |

## Statuts E5 et contrat partagé

`coverage.csv` garde le statut E5 explicite. La colonne « statut du contrat le plus proche » est une **proposition à faire valider par E4**, non appliquée ; `doc/CONTRATS.md` n'est pas modifié.

| Statut E5 | Statut du contrat le plus proche (proposition) | Signification | Cas ici |
|---|---|---|---:|
| `out_of_scope` | `inventory_only` | compteur inventorié sans scénario (rôle de site autre que S_train, S_dev_new ou S_test_new, par ex. exclu par E1) ; reste visible avec sa raison | 3 |
| `stale_history` | `insufficient_history` | historique assez long mais dernière mesure plus ancienne que le seuil de fraîcheur provisoire ; aucune méthode à la demande n'est appelée | 11 |
| `no_available_method` | aucun équivalent | données suffisantes et récentes mais aucune méthode utilisable (non implémentée en amont ou dépendance absente) ; rien n'est calculé, ce n'est pas une erreur | 0 |
| `unavailable` | aucun équivalent | au moins une méthode éligible a été appelée sans produire aucun horizon ni exception ; reprend le statut `unavailable` de prediction_status (CONTRATS §7) | 0 |

## Effet du budget local (nouveaux sites)

| Origine | Statut | Compteurs | Heures mesurées dans le support, par budget | Méthodes éligibles | Raison |
|---|---|---:|---|---|---|
| 2026-06-30T22:00:00+00:00 | `complete` | 5 | 24 h : 24 ; 72 h : 72 ; 168 h : 168 | e3-chronos2-adapted;e3-chronos2-frozen;e3-chronos2-adapted-precomputed;e3-chronos2-frozen-precomputed |  |
| 2026-06-30T22:00:00+00:00 | `data_unavailable` | 10 | 24 h : 0 ; 72 h : 0 ; 168 h : 0 | aucune | `no_measured_history_before_local_support` |
| 2026-08-31T22:00:00+00:00 | `complete` | 5 | 24 h : 24 ; 72 h : 72 ; 168 h : 168 | e3-chronos2-adapted;e3-chronos2-frozen;e3-chronos2-adapted-precomputed;e3-chronos2-frozen-precomputed |  |
| 2026-08-31T22:00:00+00:00 | `data_unavailable` | 10 | 24 h : 0 ; 72 h : 0 ; 168 h : 0 | aucune | `no_measured_history_before_local_support` |
| 2026-11-12T23:00:00+00:00 | `complete` | 15 | 24 h : 24 ; 72 h : 72 ; 168 h : 168 | e3-chronos2-adapted;e3-chronos2-frozen;e3-chronos2-adapted-precomputed;e3-chronos2-frozen-precomputed |  |

Compteurs dont le statut change selon le budget : **0**.

- `data_unavailable` : aucune heure mesurée dans le support, même avec le plus grand budget (168 h) ; augmenter le budget ne change rien.

## Hypothèses provisoires et résultats mesurés

| Élément | Valeur | Statut |
|---|---|---|
| Ordre des méthodes (routage) | `e5-routing-v0.4` | provisoire, non validé par E4 (pas encore fondé sur des scores) |
| Seuil de fraîcheur | 168 h | provisoire E5, non validé scientifiquement |
| Historique minimal E3 | 1 h | provisoire E5 (E3 n'a pas déclaré de minimum) |
| Historique minimal E2 | 168 h | dérivé du décalage saisonnier déclaré par E2 (`baseline.SEASONAL_LAG`) |
| Latence de publication | 24 h | hypothèse de la configuration commune ; protocole au statut `inconnu` |
| Origines | techniques | choix E5, pas des cas E4 |
| Effectifs et taux de couverture | ci-dessus | **mesurés** sur l'instantané, reproductibles (empreintes dans le manifeste) |

## Limites

- Origines techniques, pas des cas E4 ; une origine dans la période de test E4 décrit seulement la disponibilité des données, aucun score n'est calculé.
- Seuil de fraîcheur provisoire, non validé scientifiquement.
- Méthodes réellement exécutées : référence E2 pour les sites connus (MLP non branché). Nouveaux sites : Chronos non installé et prévisions E3 enregistrées indexées par cas E4 ; elles ne correspondent pas aux identifiants techniques, d'où l'absence de prévision calculée pour ces sites.
- `fallback_complete` pour les sites connus signifie que la méthode préférée (MLP E2) n'est pas disponible ; la prévision vient de la référence E2.
