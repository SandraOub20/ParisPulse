# Journal individuel - Ania Garoui (équipe 2, sites connus)

Format : [doc/SUIVI_ET_REMISE.md §4](../../doc/SUIVI_ET_REMISE.md). Entrées les plus récentes en haut. Synthèse d'équipe dans [E2_SUIVI.md](../teams/E2_SUIVI.md).

---

## 2026-11-24 - HGB sites connus (`tabular.py`), premier apprentissage réel et sauvegarde du modèle

- **Date et journée** : 2026-11-24
- **Question / objectif personnel** : écrire le second modèle sites connus, un gradient boosting par histogrammes (HGB), à partir des variables `f1.0`. Il doit apprendre sur les mêmes compteurs et les mêmes origines que le MLP, sans fuite, et refuser un cas avec un motif plutôt que prévoir n'importe quoi. Le but est de le comparer au MLP et aux références dans EXP-E2-03.
- **Travail réalisé et outils utilisés** (VS Code, Claude Code, Python, pandas, scikit-learn 1.9.1, joblib, pytest, ruff) :
  - Bilan de l'avancement d'E2 depuis le 20/11 (MOD-007 et MOD-008 : socle `train.py`, MLP d'Idir et Esther), puis plan de développement du HGB.
  - Squelette de [tabular.py](../../src/models/known/tabular.py) et de [tests/test_known_tabular.py](../../tests/test_known_tabular.py) : réglages, `HGBModel`, `HGBForecast`, codes de refus `hgb_*`, docstrings de chaque fonction ; « hgb » déclaré dans le registre de `train.py`. Entrée MOD-009.
  - Écriture complète de `tabular.py`. Entrée MOD-010.
    - `hgb_hyperparameters` : réglages contrôlés, clé inconnue refusée.
    - `fit_hgb` : contrôle des origines avant toute lecture de cible, variables `f1.0` (`build_training_frame`), holdout = 4 semaines avant `fit_cutoff` en journées entières (jamais le découpage aléatoire de sklearn), nombre d'arbres choisi par `staged_predict` (patience 20), puis réapprentissage avec ce nombre d'arbres.
    - `predict_hgb` / `predict_frame` : refus motivé (`hgb_origin_not_midnight`, `hgb_origin_before_fit_cutoff`, `hgb_no_history`, `hgb_context_missing`, `hgb_non_finite_output`), sorties bornées à ≥ 0.
    - `save_hgb` / `load_hgb` et la commande `python -m src.models.known.tabular`.
    - Ablation par groupe de contexte passée par le réglage `context_groups` (D-12), sans changer `TrainConfig`.
  - 36 tests synthétiques, sans torch.
  - Essai sur données réelles et fiche [E2-TECH-004](../experiments/E2-TECH-004.md).
  - Correction de la sauvegarde (format 2, voir l'analyse), puis apprentissage avec sauvegarde : modèle `artifacts/models/e2-hgb-ctx-20260701-s0-b357/` (`model.joblib` 1,3 Mo, `metadata.json`, `training_report.json`).
  - Commits sur `Team2` : `3cfdb4b` (HGB, tests, fiche), `5d007f9` (fiche et suivi MOD-009/010), `e6fe87e` (correction de la sauvegarde et modèle), puis fusion de `dev` (`da54dc5`).
  - Mise au point personnelle : rôle de `schemas.py` (formats échangés) et de `registry.py` (catalogue destiné à E5, non implémenté), à ne pas confondre avec le registre d'apprentissage `train.register_backend`.
- **Comparaison ou contrôle effectué** :
  - Modifier tout ce qui suit `fit_cutoff` ne change pas les prévisions ; même graine, même modèle et même nombre d'arbres.
  - Le holdout regroupe des journées entières, commence 4 semaines avant la coupure, et ses cibles sont publiées à la coupure ; une latence différente de la configuration est refusée (D-22).
  - Calcul en bloc égal au calcul cas par cas (écart ≤ 1e-9).
  - Aller-retour `train.save_model` / `train.load_model` : mêmes prévisions ; modèle incompatible (format, version de variables, colonnes, latence, objet étranger) refusé.
  - Sur données réelles : le nombre d'arbres retenu (342) est bien le minimum de la courbe du holdout ; le holdout compte 2 560 origines et 61 370 cibles, comme l'arrêt anticipé du MLP (E2-TECH-003) : les deux modèles voient les mêmes journées.
  - Après sauvegarde : `train.load_model("e2-hgb-ctx-20260701-s0-b357")` relit le modèle, l'empreinte SHA-256 correspond à `metadata.json`, et le bilan redonne les chiffres de l'essai.
- **Données, protocole et versions** : `hist-20261117` ; protocole non validé ; `fit_cutoff` au 01/07/2026 minuit Paris (`2026-06-30T22:00Z`), apprentissage depuis le début des données (D-17), comme le MLP ; latence 24 h ; contexte complet ; graine 0 ; réglages par défaut (`loss="absolute_error"`, `learning_rate=0.1`, 500 arbres au plus, `refit_on_holdout=False`, `categorical=False`). Tests sans les fichiers du MLP (torch absent du `.venv` local).
- **Résultat obtenu, avec lien vers la preuve** :
  - Tests : 208 passés et 17 ignorés au squelette ; 242 passés après MOD-010 ; 244 après la correction ; 290 après la fusion de `dev` (dont 38 pour le HGB). `ruff check` et `ruff format --check` sans problème.
  - Apprentissage réel ([E2-TECH-004](../experiments/E2-TECH-004.md)) : 97 compteurs, 49 groupes de sites, 9 groupes E3 exclus ; 2 082 454 lignes et 87 084 origines en apprentissage ; 342 arbres sur 500 ; 4 min 38 s au total, dont 44 s de variables et 125 s pour les deux apprentissages HGB ; NaN ≤ 0,33 % par variable.
  - Contrôle sur le holdout de juin (95 compteurs, 61 314 cellules communes, MAE macro) : HGB 17,9 vélos/h, `profile_median_4w` 20,3, `lag_168h` 24,5.
- **Analyse critique et décision** :
  - Le 17,9 de juin n'est qu'un contrôle de bon fonctionnement : juin a servi à choisir le nombre d'arbres, les références sont lues sans repli, et le protocole n'est pas validé. Il n'est pas comparable au 17,5 du MLP : le MLP écarte les fenêtres trop vides, le HGB les garde car il tolère les NaN, donc les cellules diffèrent.
  - La courbe du holdout est plate après environ 200 arbres (18,3 → 17,9) : le nombre exact d'arbres compte peu.
  - Le HGB refuse beaucoup moins de cas que le MLP (pas de refus pour une fenêtre clairsemée) : la comparaison devra se faire sur les mêmes cas complets.
  - **Erreur trouvée sur la sauvegarde** : lancée par `python -m src.models.known.tabular`, la commande enregistrait l'objet sous le nom `__main__.HGBModel`, que `train.load_model` ne retrouvait plus. Les tests ne le voyaient pas, car ils importent le module normalement. Correction : `model.joblib` contient un dictionnaire de champs (`SAVED_FIELDS`), et `load_hgb` reconstruit l'objet puis refait tous les contrôles (`FILE_FORMAT = 2`). Un test vérifie que le fichier ne contient aucune classe du module. Leçon : tester aussi le chemin réel d'utilisation (la commande), pas seulement l'import.
  - Décisions : la loss reste `absolute_error` (elle vise directement la MAE), le choix définitif revient à E4 ; Idir branche `hgb` et `mlp` dans `predict.py`.
  - Limites laissées ouvertes :
    - `metadata.json` indique `code_version = 5d007f9-dirty`, car le modèle a été écrit avant le commit de la correction (toujours le cas au 28/11) ;
    - `train.load_model` échoue si `tabular` n'est pas importé avant (`predict.py` doit faire cet import) ;
    - aucune référence de gradient boosting dans [BIBLIOGRAPHIE.md](../../doc/BIBLIOGRAPHIE.md) (Friedman 2001, LightGBM 2017, M5 proposés, non lus) ;
    - mémoire non mesurée sous Windows.
  - Une mise à jour du suivi et des README pour la correction de la sauvegarde a été préparée le même jour, mais n'a pas été commitée : elle ne figure pas dans la version actuelle de [E2_SUIVI.md](../teams/E2_SUIVI.md).
- **Partenaire / retour reçu / usage vérifié** (relu le 2026-11-28, travail des partenaires, pas le mien) :
  - Idir a branché le HGB dans `predict.py` avec repli sur la référence (MOD-011), puis l'a désigné modèle servi par défaut (`DEFAULT_MODEL_RUN_IDS`, D-24).
  - [EXP-E2-03](../experiments/EXP-E2-03.md), figée le 24/11 et validée par l'équipe : `max_iter=2000` retenu pour tous les HGB, `b357` conservé (prévisions identiques à la version à 2 000). Scores officiels d'E4 sur la validation : HGB 22,25, MLP 22,23 / 22,35 / 22,59 selon la graine, `reference_profile` 27,01, `reference` 29,75. Selon la règle figée, **le HGB est retenu pour l'application**.
  - [EXP-E2-04](../experiments/EXP-E2-04.md) (j'en suis responsable car j'ai construit les groupes de contexte ; Idir l'a figée et calculée, j'ai été prévenue) : le contexte aide le HGB (22,25 avec, 22,90 sans), surtout le calendrier (jours fériés : 24,31 contre 33,88) ; la météo prévue dégrade légèrement les jours de pluie.
  - [EXP-E2-TEST](../experiments/EXP-E2-TEST.md), test final lu une fois après le gel D-07 : HGB 19,86, MLP A 17,41, références 25,16 et 27,64 ; le HGB ne se replie sur aucun cas. Le MLP fait mieux pendant les ruptures d'automne, le HGB en semaines normales.
  - E5 utilise le HGB comme modèle par défaut sur `dev` (preuve consignée dans le suivi le 28/11).
- **Prochaine étape** :
  - Réécrire le modèle depuis un code commité pour lever `5d007f9-dirty`, si l'équipe le juge utile (sinon le noter comme limite dans le rapport).
  - Consigner dans le suivi la correction de la sauvegarde (format 2, commit `e6fe87e`), après accord de l'équipe.
  - Lire et ajouter à la bibliographie les références sur le gradient boosting.

---

## 2026-11-20 - Variables `f1.0` pour le modèle sites connus

- **Date et journée** : 2026-11-20
- **Question / objectif personnel** : construire des variables utilisables par un modèle sites connus, sans information future, identiques à l'apprentissage et à l'inférence, et découpées pour permettre l'ablation « avec / sans calendrier ».
- **Travail réalisé et outils utilisés** (VS Code, Claude Code, Python 3.11, pandas, numpy, pytest, ruff) :
  - Relecture du suivi d'équipe (MOD-003 à MOD-005) et vérification des données d'E1 (`hist-20261117`) ; décompression de l'archive.
  - Plan proposé puis validé (décisions D-12 à D-16) : ablation par groupes de contexte, météo observée exclue, décalages en UTC, pas d'identifiant de compteur, 97 compteurs `S_train`.
  - Écriture de [features.py](../../src/models/known/features.py) (`f1.0`) : calendrier de base, historique (décalages 168/336 h, profil 4 semaines, niveaux, tendance, manques, zéros), contexte (fériés, vacances, grèves, météo prévue). Un seul calcul sert aux deux chemins (un cas, ou tous les cas d'un compteur). Entrée MOD-006.
  - 15 tests dans [tests/test_known_features.py](../../tests/test_known_features.py) ; mise en forme de `registry.py`.
  - Essai technique [E2-TECH-002](../experiments/E2-TECH-002.md) sur les données réelles.
- **Comparaison ou contrôle effectué** :
  - Cas construit autour du passage à l'heure d'été (30/03/2025) : heure locale, jointure des fériés sur la date locale (le 30/03 n'a que 23 heures, h24 tombe le 31/03), zéro mesuré contre valeur manquante, bulletin météo ou grève publiés trop tard.
  - Modifier le futur (comptages et contexte) ne change aucune variable, même sans le filtrage de `build_inputs`.
  - Égalité des deux chemins de calcul : sur le cas construit et sur 12 couples réels tirés au hasard.
  - Cohérence avec les références : `lag_168h` = `lookup_lagged`, `profile_median_4w` = `weekly_profile_reference`.
  - 4 lignes réelles vérifiées en relisant `counts.csv` et `context.csv`.
- **Données, protocole et versions** : `hist-20261117` (empreintes conformes au manifeste) ; protocole non validé ; `fit_cutoff` provisoire au 01/06/2026 (première origine de validation de `proto-v0`) ; latence 24 h ; branche `Team2`, non commitée.
- **Résultat obtenu, avec lien vers la preuve** :
  - 181 tests passés, ruff sans problème.
  - Jeu d'apprentissage réel : 97 compteurs, 87 826 couples compteur/origine, 2 075 614 lignes, 374 Mo, 204 s ; NaN ≤ 0,33 % sur l'historique, 0 % sur le contexte ([E2-TECH-002](../experiments/E2-TECH-002.md)).
- **Analyse critique et décision** :
  - Avec 24 h de latence, un décalage de 24 h n'est pas utilisable pour tous les horizons : seuls les décalages ≥ 48 h le sont. D'où 168 et 336 h.
  - La météo prévue se joint sur la fin de l'heure (`interval_end`), pas sur son début : une erreur ici aurait décalé la météo d'une heure sans erreur visible.
  - Les jours fériés sont rares en validation (2 jours) et absents du test d'octobre : l'ablation sur les fériés aura peu d'effectif. Les vacances et les grèves varient davantage.
  - Le calcul « en bloc » réutilise exactement le calcul « par cas », et un test le prouve : c'est ce qui garantit des variables identiques à l'apprentissage et à l'inférence.
- **Partenaire / retour reçu / usage vérifié** : aucun pour l'instant. À présenter à E3 (bibliothèque partagée, nouvelles signatures) et à E1 (lecture de `context.csv`).
- **Prochaine étape** :
  - Prévenir E3 et E1, et consigner leur retour.
  - Choisir un premier modèle justifié par la bibliographie et coder `train.py` (I2 : aligner `TrainedModel` sur le gabarit des métadonnées).
  - Attendre la validation du protocole avant l'ablation avec / sans calendrier.

---

## 2026-11-19 - Squelette `src/models`, revue de cohérence et premières corrections

- **Date et journée** : 2026-11-19
- **Question / objectif personnel** : poser des interfaces E2 stables avant de coder, et vérifier qu'elles respectent le sujet, le plan et les contrats communs. Le but est de pouvoir raccorder rapidement la référence hebdomadaire à E4 et E5.
- **Travail réalisé et outils utilisés** (VS Code, Claude Code, Python) :
  - Écriture du squelette de `src/models` : création de [schemas.py](../../src/models/schemas.py), qui contient `Case`, `ForecastInputs`, `ForecastResult`, `RunCost`, les colonnes des CSV et `target_timestamps()` (implémentée). Squelettes de [registry.py](../../src/models/registry.py), [baseline.py](../../src/models/known/baseline.py), [features.py](../../src/models/known/features.py), [train.py](../../src/models/known/train.py) et [predict.py](../../src/models/known/predict.py). Entrée MOD-001.
  - Création du document de suivi d'équipe [E2_SUIVI.md](../teams/E2_SUIVI.md) : règles de mise à jour, état d'avancement, journal des modifications, décisions.
  - Revue de cohérence des squelettes face au [sujet](../../ParisPulse_Sujet_etudiants.pdf) (12 p.), au [plan](../../PLAN_PROJET.md), à [CONTRATS](../../doc/CONTRATS.md), au [PROTOCOLE](../../doc/PROTOCOLE_EVALUATION.md), à l'[ARCHITECTURE](../../doc/ARCHITECTURE.md) et aux gabarits CSV.
  - Application de deux corrections et ajout de la rubrique Incohérences (§10) au suivi. Entrée MOD-002.
- **Comparaison ou contrôle effectué** :
  - Colonnes `FORECAST_COLUMNS` et `CASE_RUNS_COLUMNS` comparées aux gabarits `forecasts.csv` et `case_runs.csv` : identiques. Champs de `Case` comparés à `cases.csv` : identiques.
  - `target_timestamps(2025-03-29T23:00Z)` : 24 heures UTC consécutives à travers le passage à l'heure d'été.
  - Calcul de la latence : avec `publication_lag_hours = 24`, la valeur t − 168 h reste disponible pour les 24 horizons (la donnée utile pour h = 24 est disponible à origin − 120 h).
  - Import des modules `src/models` après modification : OK.
- **Données, protocole et versions** : aucune donnée réelle utilisée (en attente d'E1 et E4). Protocole au statut « proposé, non validé ». Branche `Team2-squelette`, non commitée. Vérifications faites avec Python 3.13.1 système, alors que le projet cible 3.11 ; ruff non exécuté (`uv` local trop ancien).
- **Résultat obtenu, avec lien vers la preuve** :
  - Ma première revue (MOD-001) concluait « aucune incohérence critique ». La seconde revue a montré que c'était faux : 5 incohérences critiques, 5 importantes et 3 mineures, listées dans [E2_SUIVI.md §10](../teams/E2_SUIVI.md#10-incohérences-relevées-et-suivi).
  - C1 corrigée : le mot « nul » laissait confondre zéro et valeur manquante. Un `y_pred = 0` aurait compté un cas comme complet et faussé la MAE, et exclure les zéros des cibles contredisait le sujet (p. 3).
  - C2 corrigée : les fériés étaient dans les variables calendaires toujours présentes, donc l'ablation « avec / sans calendrier » ne les retirait pas. Ils sont maintenant dans `context_features`, seule partie retirée par `use_context=False`.
- **Analyse critique et décision** :
  - Une première relecture rapide ne suffit pas : il faut confronter chaque docstring aux gabarits CSV et au sujet, mot par mot. L'ambiguïté « nul » aurait pu fausser les scores sans erreur visible.
  - Décisions prises :
    - C3 (`available_at` et `site_group_id` absents de `counts.csv`) : reportée jusqu'à la version finale des données (D-08).
    - C4 : la signature `predict_24h` est exigée par E5 ; sa coexistence avec l'interface du registre sera traitée plus tard (D-09).
    - C5 : Prophet sera d'abord testé pour juger de sa viabilité, avant toute discussion d'intégration (D-10).
- **Partenaire / retour reçu / usage vérifié** :
  - E5 a exigé la signature `predict_24h(case, history, variant)`.
  - Pas encore de retour d'E3 ni d'E1 sur le changement d'interface de `calendar_features` (paramètre `calendar` retiré) : à leur communiquer.
  - Aucun usage vérifié par un partenaire à ce stade.
- **Prochaine étape** :
  - Prévenir E1 et E3 du changement de `calendar_features`, et présenter `schemas.py` aux autres équipes (D-01).
  - Mettre `uv` à jour, puis vérifier avec Python 3.11 et ruff.
  - Obtenir un premier `counts.csv` réel (E1) et un `cases.csv` (E4), puis coder `lookup_lagged`, `fallback_value` et `weekly_reference`, avec un calcul à la main sur un petit cas (zéro observé, heure absente, changement d'heure).
  - Tester Prophet hors intégration.
