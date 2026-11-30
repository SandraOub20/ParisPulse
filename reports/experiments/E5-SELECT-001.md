# E5-SELECT-001 - Choix entre les deux références E2 pour le routage des sites connus

> **PREUVE E5 PROVISOIRE.** Le protocole d'évaluation (`doc/PROTOCOLE_EVALUATION.md`) est
> au statut « proposé » et n'a pas été validé par le professeur. Le score ci-dessous n'est
> pas le score officiel d'E4. Aucun choix issu de cette fiche n'est présenté comme validé.

- **Date, équipe, responsable :** 24/11/2026, E5, responsabilité « Application et passage
  à l'échelle » (choix justifiés). Partenaires : aucun contacté. Composants utilisés sans
  modification : références `weekly_naive` et `weekly_profile_median` (E2), cas
  `proto-v1` (E4, branche `Team4` non fusionnée), instantané `hist-20261117` (E1).
- **Statut de la fiche :** **pré-enregistrée** le 24/11/2026, avant tout calcul d'erreur.
  Les sections « Question », « Population », « Mesure » et « Règle de décision » ne sont
  plus modifiées après le calcul. Toute écart sera signalé au §« Écarts au plan ».

## Question et hypothèse

Le routage `e5-routing-v0.2` préfère `e2-weekly-naive` (y(t − 168 h)) à
`e2-weekly-profile-median` (médiane de y(t − k × 168 h), k = 1..4) pour les sites connus,
sur un argument qualitatif (référence officielle E2). Sur le bloc de validation, l'une des
deux références a-t-elle une MAE macro plus faible, de façon nette ?

Aucune hypothèse directionnelle n'est retenue : la médiane peut être plus robuste à une
semaine atypique, la valeur unique plus réactive.

## Population (fixée avant calcul)

- Cas : `data/evaluation/proto-v1/cases.csv` (lu sur `origin/Team4` sans changer de
  branche), contrôlé par l'empreinte `cases_sha256` de `cases_manifest.json`.
- Filtre : `scenario = known_site` **et** `temporal_split = validation` → 6 014 cas
  attendus (97 compteurs × 62 origines, du 01/07 au 31/08/2026 à minuit, heure de Paris).
- **Test exclu** : aucun cas `test` n'est lu pour calculer ; le programme refuse toute
  heure cible postérieure à la fin de la période de validation déclarée par le manifeste
  E4 (fin du 31/08/2026, heure de Paris).
- Données : instantané `hist-20261117` (empreinte `counts.csv` contrôlée contre le manifeste
  E4). Entrées : mesures publiées seules (règle D-11), latence 24 h ; le filtrage causal est
  fait par E2 dans `predict_24h`.

## Mesure (protocole §6)

1. Chaque méthode est appelée seule via `service.request_forecast` (sans routage entre
   elles), avec son repli horaire interne déclaré par E2.
2. Erreurs par cas : `v1_service.evaluate_local` (vérité terrain = `count_raw` si
   `is_scoreable`).
3. **Population comparée principale** : intersection des cas complets (24 horizons) des
   deux méthodes ; même masque d'heures réellement mesurées pour les deux (contrôlé).
4. **MAE_c** par compteur sur ses heures évaluables, puis **MAE_macro** = moyenne non
   pondérée des MAE_c ; un compteur sans heure évaluable vaut `null` (jamais 0).
5. Rapportés aussi : cas attendus, complets, comparés, heures comparées, compteurs
   évaluables, couverture 24 h, cas avec repli, RMSE et biais (moyennes par compteur).
6. **Analyse secondaire** (non décisionnelle) : même calcul en retirant les cas dont
   l'historique est périmé selon le seuil provisoire de 168 h (`routing.MAX_HISTORY_AGE_HOURS`).
7. **Diagnostics** (non décisionnels) : MAE par horizon, victoires par compteur, WAPE
   (Σ|erreur| / Σ observé) global et par compteur, **hors protocole**. MAPE exclue (zéros).

## Règle de décision (fixée avant calcul)

- Différence par compteur : d_c = MAE_c(profil) − MAE_c(naïve), sur les compteurs
  évaluables pour les deux méthodes. Différence moyenne = MAE_macro(profil) − MAE_macro(naïve).
- Intervalle de confiance à 95 % : bootstrap apparié sur les compteurs, 2 000 tirages,
  graine 20261124, percentiles 2,5 % et 97,5 %.
- **Préférer `e2-weekly-profile-median`** seulement si la différence moyenne est
  négative **et** si la borne supérieure de l'intervalle est strictement négative.
- **Sinon, conserver `e2-weekly-naive`** (choix actuel). Égalité ou résultat non
  concluant : ordre actuel conservé.
- Le routage n'est **pas** modifié par cette expérience. Un éventuel changement
  (`v0.3`) ferait l'objet d'une étape séparée, approuvée, marquée provisoire.

## Contrôles prévus

- Aucun cas de test lu ; refus de toute cible hors validation.
- Empreintes des cas et de `counts.csv` égales à celles du manifeste E4.
- Même ensemble de cas et même masque d'heures pour les deux méthodes.
- Absence de fuite : modifier les observations des heures cibles ne change pas les
  prévisions (test synthétique).
- Bootstrap reproductible (graine fixée).

## Résultats mesurés

> **PREUVE E5 PROVISOIRE** — protocole non validé par le professeur ; pas un score
> officiel E4. Calcul du 24/11/2026, 1 202 s, `routing` inchangé (`e5-routing-v0.2`).

**Intégrité.** Empreintes cas et `counts.csv` conformes au manifeste E4 ; 6 014 cas
`validation`/`known_site`, 0 cas de test ; 6 014 cas complets pour chaque méthode
(couverture 24 h = 100 %) ; 133 624 heures comparées, même masque pour les deux méthodes
(identique à l'essai à blanc) ; aucune prévision négative ou manquante. Recalcul
indépendant depuis les erreurs horaires : mêmes MAE, même différence, même intervalle.

**Population principale** (intersection des cas complets, 6 014 cas, 95 compteurs
évaluables sur 97 ; les deux sens de `100047545` n'ont aucune heure évaluable : `null`) :

| Méthode | MAE macro | RMSE (moy. compteurs) | Biais (moy. compteurs) | Cas avec repli |
|---|---:|---:|---:|---:|
| `e2-weekly-naive` | **29,75** | 53,67 | +2,15 | 628 |
| `e2-weekly-profile-median` | **27,01** | 47,02 | +8,15 | 204 |

Différence MAE_macro(profil) − MAE_macro(naïve) = **−2,73 vélos/h**, IC 95 % bootstrap
apparié sur 95 compteurs **[−3,22 ; −2,29]**. Le profil a la MAE la plus faible sur
**91 compteurs sur 95** (4 en faveur de la naïve, écarts de 0,13 à 0,83).

**Analyse secondaire** (cas à historique périmé retirés, seuil provisoire 168 h) :
5 758 cas, 133 548 heures, 95 compteurs ; différence −2,73, IC [−3,22 ; −2,29] :
conclusion inchangée.

**Diagnostics (non décisionnels).** MAE par horizon : profil meilleur sur 22 horizons sur 24
(naïve meilleure aux horizons 9 et 10, soit 07–08 h UTC). WAPE global (hors protocole) :
0,349 (naïve) contre 0,318 (profil) ; WAPE médian par compteur 0,374 contre 0,335 ;
WAPE non défini pour les 2 compteurs sans heure évaluable.

## Analyse, limites et décision

**Décision selon la règle pré-enregistrée :** différence moyenne négative et borne
supérieure de l'IC strictement négative → **la règle désigne `e2-weekly-profile-median`**
comme préférable à `e2-weekly-naive` sur la validation. C'est une **preuve E5 provisoire**.

**Le routage n'est pas modifié par cette expérience** (consigne). Un passage en `v0.3`
plaçant le profil avant la naïve demande une étape séparée et approuvée, et reste
provisoire tant que le protocole n'est pas validé et qu'E4 n'a pas produit de score officiel.

**Limites.**
- Une seule période de validation (juillet–août 2026), estivale : le résultat peut ne
  pas se transposer à d'autres saisons.
- Le profil a un biais positif plus fort (+8,15 contre +2,15) : il surestime davantage en
  moyenne, ce qui est cohérent avec une médiane sur 4 semaines quand le trafic baisse en
  été, sans que cette cause soit démontrée ici. Sa MAE et sa RMSE restent plus faibles.
- Les méthodes sont comparées telles qu'E2 les livre, avec leur repli horaire interne
  (628 cas avec repli pour la naïve, 204 pour le profil).
- IC fondé sur le rééchantillonnage des compteurs ; la dépendance entre jours d'un même
  compteur est absorbée dans MAE_c, pas modélisée séparément.
- Score E5 calculé avec `v1_service.evaluate_local`, pas avec le code d'évaluation E4.

## Écarts au plan

Consignés **avant** le calcul réel ; population, mesure et règle de décision inchangées.

1. **Garde-fou supplémentaire (24/11/2026, avant le calcul) :** toutes les lignes
   d'historique postérieures à la fin de la validation (à partir du 31/08/2026 22:00 UTC)
   sont retirées de l'instantané avant toute évaluation (`trim_history_to_validation`) :
   203 513 lignes retirées, dernière ligne gardée 2026-08-31T21:00Z. Les observations de
   la période de test n'entrent donc jamais dans le calcul, même filtrées ensuite par E2.
2. **Essai à blanc réel (`--dry-run`, sans prévision ni score) :** empreintes conformes au
   manifeste E4, 6 014 cas `validation`/`known_site`, mêmes cas, mêmes entrées, même coupure
   (origine − 24 h) et même masque d'heures évaluables pour les deux méthodes ;
   133 624 heures évaluables, 401 cas sans heure évaluable.
3. **Exécution prématurée interrompue (transparence) :** un lancement du calcul réel a eu
   lieu avant la présentation des garde-fous, puis a été arrêté manuellement après environ
   500 cas traités en mémoire. Aucun score n'a été agrégé, affiché ni écrit ; aucun fichier
   de résultat n'a été produit. La règle de décision n'a pas été modifiée depuis.

Retouche après la mesure, avant publication (28/11/2026) :

4. **Chemin personnel masqué :** dans `E5-selection/manifest.json`, la valeur de
   `--errors-out` (dossier temporaire de la machine de mesure, hors dépôt) est remplacée
   par `<errors-out>`. Seule modification ; scores, empreintes et autres champs inchangés.

## Lien vers données de résultats

`reports/experiments/E5-selection/` (scores au format `doc/templates/scores.csv`, scores
par compteur, manifeste). Les erreurs horaires détaillées restent hors dépôt (volume).

## Retour d'un partenaire et preuve d'utilisation

À obtenir d'E4 (score officiel) après validation du protocole par le professeur.

## Suite donnée (après les résultats)

Étape séparée, approuvée par la responsable E5 le 24/11/2026 : le routage passe en
**`e5-routing-v0.3`**, ordre des sites connus `e2-mlp` (non branché) →
`e2-weekly-profile-median` → `e2-weekly-naive`. Ce routage reste **provisoire** : ni le
professeur ni E4 ne l'ont validé. Les résultats ci-dessus n'ont pas été recalculés ; ils
ont été obtenus avec `e5-routing-v0.2`, qui n'intervient pas dans la comparaison (chaque
méthode a été appelée seule).
