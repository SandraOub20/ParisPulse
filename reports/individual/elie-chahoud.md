# Journal individuel - Elie Chahoud

**Rôle :** Responsable E5 – Application et passage à l'échelle.

> **RECONSTRUCTION RÉTROSPECTIVE.** Ce journal a été rédigé à partir du 25/11/2026, et non au
> fil du projet, depuis les journaux de session, le reflog Git, les manifestes et les fichiers.
>
> - *Confirmée* : événement horodaté ; *approximative* : date de fichier seule ; *inconnue* :
>   aucune preuve.
> - Les heures, locales, situent des événements enregistrés et **ne mesurent pas un temps de
>   travail**.
> - Les dates des journées J1–J3 sont inconnues, à compléter.
> - Sauf mention contraire, les fichiers cités sont dans `src/app/`, `tests/` ou
>   `reports/experiments/`. Les journaux de session et le journal Windows sont hors dépôt.
>
> **Attribution.** Elie Chahoud a défini le périmètre, donné les consignes, examiné et contesté
> des résultats et approuvé les étapes expérimentales. Claude Code a assisté l'implémentation,
> les tests, l'exécution, l'analyse et la documentation ; l'auteur ne prétend pas avoir écrit
> chaque ligne ni lancé chaque expérience.

Le rapport technique est un document distinct :
[E5-application-passage-echelle-rapport-final.md](E5-application-passage-echelle-rapport-final.md).

## 1. 10/11/2026 - Dépôt local

- **Date et journée :** 10/11/2026, 16:39–16:44 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** inconnu.
- **Travail réalisé et outils utilisés :** clone, puis passage sur `Team5-eval` ; Git. Le reflog ne prouve pas qui a agi.
- **Expérience ou contrôle effectué :** aucun documenté.
- **Versions et liens vers les fichiers/résultats :** `9b5a6b8` ; reflog local.
- **Résultat et analyse critique :** copie locale ; aucune contribution E5 établie par cette preuve.
- **Décision ou adaptation :** aucune documentée.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté.
- **Prochaine étape :** inconnue.

## Période sans activité documentée : 10/11 (après 16:44) au 24/11/2026 (avant 10:15)

Aucune preuve d'activité n'a été retrouvée. Cette absence de preuve n'établit pas une absence de travail. À compléter par Elie Chahoud si nécessaire.

## 2. 24/11/2026 - Branche et périmètre

- **Date et journée :** 24/11/2026, 10:33–10:47 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** définir un périmètre sans empiéter sur les autres.
- **Travail réalisé et outils utilisés :** consignes d'Elie Chahoud ; inspection, `fetch`, création de la branche locale et avance rapide avec Claude Code et Git.
- **Expérience ou contrôle effectué :** comparaison `dev`/branche ; fusion simulée sans conflit.
- **Versions et liens vers les fichiers/résultats :** `Team5-fiabilité`, `73478fd` ; reflog.
- **Résultat et analyse critique :** branche alignée sur `dev`, rien de poussé. Le rôle cité à 10:33 et 10:35 était « Reliability, Export and Testing » ; à partir de 10:40, application et passage à l'échelle.
- **Décision ou adaptation :** se limiter à ses modules, réutiliser l'existant.
- **Partenaire, retour reçu et usage vérifié :** brouillon de message créé ; aucune preuve d'envoi ni de réponse.
- **Prochaine étape :** service.

## 3. 24/11/2026 - Service d'orchestration

- **Date et journée :** 24/11/2026, 10:48–10:56 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** offrir un point d'entrée commun aux méthodes E2/E3.
- **Travail réalisé et outils utilisés :** option et limites choisies par Elie Chahoud ; code et tests avec Claude Code ; uv, pytest, ruff.
- **Expérience ou contrôle effectué :** tests du catalogue, des refus, erreurs et 24 horizons ; référence E2 réelle.
- **Versions et liens vers les fichiers/résultats :** `service.py`, `test_app_service.py`.
- **Résultat et analyse critique :** tests d'abord impossibles (environnement absent), puis 10 réussis.
- **Décision ou adaptation :** installation par la procédure du projet, approuvée.
- **Partenaire, retour reçu et usage vérifié :** méthodes E2/E3 réutilisées ; aucun retour documenté.
- **Prochaine étape :** routage.

## 4. 24/11/2026 - Routage v0.1

- **Date et journée :** 24/11/2026, 10:56–10:59 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** choisir une méthode selon les données et disponibilités.
- **Travail réalisé et outils utilisés :** consignes d'Elie Chahoud ; code et tests avec Claude Code ; pytest, ruff.
- **Expérience ou contrôle effectué :** tests d'éligibilité, replis et indisponibilités.
- **Versions et liens vers les fichiers/résultats :** `e5-routing-v0.1` ; `routing.py`, `test_app_routing.py`.
- **Résultat et analyse critique :** 22 tests réussis ; ordre non fondé sur des scores.
- **Décision ou adaptation :** routage déclaré provisoire.
- **Partenaire, retour reçu et usage vérifié :** minimum E2 repris ; aucun retour documenté.
- **Prochaine étape :** couverture.

## 5. 24/11/2026 - Couverture du réseau

- **Date et journée :** 24/11/2026, 11:00–11:04 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** rendre visibles compteurs couverts et refus.
- **Travail réalisé et outils utilisés :** consignes d'Elie Chahoud ; code et tests avec Claude Code ; pandas, pytest, ruff.
- **Expérience ou contrôle effectué :** tests synthétiques ; contrôle réel sur 113 compteurs.
- **Versions et liens vers les fichiers/résultats :** `hist-20261117` (E1), routage v0.1 ; `coverage.py`, `test_app_coverage.py`.
- **Résultat et analyse critique :** 36 tests réussis ; effectifs décimaux corrigés ; résultats réels non conservés.
- **Décision ou adaptation :** éligibilité et réussite séparées.
- **Partenaire, retour reçu et usage vérifié :** données E1 ; aucun retour documenté.
- **Prochaine étape :** passage à l'échelle.

## 6. 24/11/2026 - Lots et mesures d'échelle

- **Date et journée :** 24/11/2026, 14:52–15:23 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** la lecture unique réduit-elle l'attente ?
- **Travail réalisé et outils utilisés :** Elie Chahoud a donné les consignes, contesté le code et réduit le périmètre ; code, tests et exécution avec Claude Code ; psutil, pytest, ruff.
- **Expérience ou contrôle effectué :** séquentiel contre lot à 10, 25 et 50 cas ; contrôle des doublons et des mesures perturbées.
- **Versions et liens vers les fichiers/résultats :** `hist-20261117`, `proto-v1` (E4), v0.1 ; `batch.py`, `benchmark_scale.py`, `E5-scalabilite.md`.
- **Résultat et analyse critique :** 4× à 26×, mémoire environ 4× ; 600 lignes identiques à 25 cas ; 60 tests E5, 283 dans le dépôt (hors tests `torch`). Mesure à 2 cas hors dépôt et non répétée ; équilibre non établi.
- **Décision ou adaptation :** benchmark arrêté et réduit ; doublons supprimés, mesures perturbées exclues des médianes.
- **Partenaire, retour reçu et usage vérifié :** données E1, chargeur E2, prévisions E3 et cas E4 réutilisés ; aucun retour documenté.
- **Prochaine étape :** revue technique.

## 7. 24/11/2026 - Revue et fraîcheur v0.2

- **Date et journée :** 24/11/2026, 15:27–15:35 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** vérifier la solidité de l'ensemble.
- **Travail réalisé et outils utilisés :** revue demandée et corrections choisies par Elie Chahoud ; analyse et code avec Claude Code.
- **Expérience ou contrôle effectué :** couverture réelle avant/après la règle.
- **Versions et liens vers les fichiers/résultats :** v0.2 ; `routing.py`, `coverage.py`.
- **Résultat et analyse critique :** l'auteur jugeait la mission terminée ; la revue a conclu que non. Règle : 4 à 5 compteurs reclassés ; 74 tests réussis.
- **Décision ou adaptation :** seuil de 168 h, provisoire et non validé scientifiquement.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté.
- **Prochaine étape :** couverture reproductible.

## 8. 24/11/2026 - Rapport de couverture

- **Date et journée :** 24/11/2026, 15:36–15:51 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** produire une couverture reproductible au format du contrat.
- **Travail réalisé et outils utilisés :** consignes et contrôles demandés par Elie Chahoud ; code et documentation avec Claude Code.
- **Expérience ou contrôle effectué :** contrôle des colonnes et budgets ; régénération identique.
- **Versions et liens vers les fichiers/résultats :** `hist-20261117`, v0.2 ; `coverage_report.py`, `E5-couverture/` (régénéré ensuite en v0.3).
- **Résultat et analyse critique :** 429 lignes ; 87 tests réussis ; budgets sans effet, aucune méthode exécutée ne les utilisant.
- **Décision ou adaptation :** statuts E5 documentés sans modifier le contrat.
- **Partenaire, retour reçu et usage vérifié :** données E1 et méthodes E2/E3 ; aucun retour documenté.
- **Prochaine étape :** justifier l'ordre des méthodes.

## 9. 24/11/2026 - E5-SELECT-001 : fiche et essai à blanc

- **Date et journée :** 24/11/2026, 15:53–16:11 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** l'ordre des références E2 est-il appuyé par la validation ?
- **Travail réalisé et outils utilisés :** protocole approuvé par Elie Chahoud ; fiche, code et tests avec Claude Code ; pandas, pytest, ruff.
- **Expérience ou contrôle effectué :** essai à blanc sur 6 014 cas ; mêmes entrées, coupures et masques.
- **Versions et liens vers les fichiers/résultats :** `hist-20261117`, `proto-v1`, v0.2 ; `E5-SELECT-001.md`, `method_selection.py`.
- **Résultat et analyse critique :** 109 tests E5, 332 dans le dépôt (hors `torch`). Claude Code a lancé le calcul réel à 15:58, avant la présentation des garde-fous ; arrêt à 16:01 après une consigne d'Elie Chahoud, vers 500 cas, sans score ni fichier de résultat selon le journal de session.
- **Décision ou adaptation :** règle inchangée ; nouvelle approbation exigée.
- **Partenaire, retour reçu et usage vérifié :** références E2 et cas E4 ; aucun retour documenté.
- **Prochaine étape :** comparaison réelle.

## 10. 24/11/2026 - E5-SELECT-001 : comparaison réelle

- **Date et journée :** 24/11/2026, 18:22–18:44 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** comparer les deux références E2 sur validation.
- **Travail réalisé et outils utilisés :** calcul approuvé par Elie Chahoud ; exécution et analyse avec Claude Code.
- **Expérience ou contrôle effectué :** MAE macro, bootstrap apparié, recalcul indépendant des agrégats.
- **Versions et liens vers les fichiers/résultats :** `hist-20261117`, `proto-v1`, v0.2 ; `E5-selection/`.
- **Résultat et analyse critique :** 27,01 (médiane) contre 29,75 (naïve) ; −2,73, IC 95 % [−3,22 ; −2,29] ; 91 compteurs sur 95. Biais plus fort (+8,15) ; un seul été ; pas un score E4.
- **Décision ou adaptation :** médiane désignée par la règle, preuve provisoire ; routage inchangé à ce stade.
- **Partenaire, retour reçu et usage vérifié :** références E2 et cas E4 ; aucun retour documenté.
- **Prochaine étape :** décider d'une v0.3.

## 11. 24/11/2026 - Routage v0.3

- **Date et journée :** 24/11/2026, 18:54–19:38 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** appliquer la preuve provisoire.
- **Travail réalisé et outils utilisés :** changement approuvé par Elie Chahoud ; code, tests et régénération avec Claude Code.
- **Expérience ou contrôle effectué :** tests d'ordre et de repli ; contrôle des résultats préservés.
- **Versions et liens vers les fichiers/résultats :** v0.3 ; `routing.py`, `E5-couverture/`.
- **Résultat et analyse critique :** 116 tests E5, 339 dans le dépôt (hors `torch`). Veille Windows 18:57–19:36 : durée de 2 373 s inutilisable. Pas de test sur cas indépendants.
- **Décision ou adaptation :** médiane avant naïve, provisoire.
- **Partenaire, retour reçu et usage vérifié :** aucune validation E4 ou professeur documentée.
- **Prochaine étape :** parcours complet.

## 12. 24/11/2026 - Parcours de bout en bout

- **Date et journée :** 24/11/2026, 19:47–19:57 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** montrer le parcours, du compteur à une prévision vérifiée ou un refus.
- **Travail réalisé et outils utilisés :** plan approuvé par Elie Chahoud ; code, tests et démonstration avec Claude Code.
- **Expérience ou contrôle effectué :** sept scénarios réels R1–R7 ; couverture comparée avant/après la refactorisation.
- **Versions et liens vers les fichiers/résultats :** v0.3 ; `workflow.py`, `E5-workflow-demo/`.
- **Résultat et analyse critique :** 132 tests E5, 355 dans le dépôt (hors `torch`) ; deux scénarios avec prévision, dont un résultat E3 enregistré ; couverture et routage incohérents sur R4 et R5.
- **Décision ou adaptation :** incohérence documentée, non corrigée, choix d'Elie Chahoud.
- **Partenaire, retour reçu et usage vérifié :** méthodes E2, résultats E3, cas E4 ; aucun retour documenté.
- **Prochaine étape :** cache.

## 13. 24/11/2026 - E5-CACHE-001 : première exécution

- **Date et journée :** 24/11/2026, 19:59–22:07 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** quand un cache réduit-il l'attente ?
- **Travail réalisé et outils utilisés :** périmètre C1–C3 isolé approuvé par Elie Chahoud à 20:01 ; fiche, code, tests et exécution avec Claude Code.
- **Expérience ou contrôle effectué :** tests d'invalidation ; lancement avec budget de 25 min.
- **Versions et liens vers les fichiers/résultats :** v0.3 ; `E5-CACHE-001.md`, `cache_experiment.py`, `E5-cache/`.
- **Résultat et analyse critique :** 151 tests E5, 374 dans le dépôt (hors `torch`) ; exécution invalide, veille 20:06–22:06, aucune mesure froid/chaud.
- **Décision ou adaptation :** aucune conclusion tirée.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté.
- **Prochaine étape :** diagnostic.

## 14. 25/11/2026 - E5-CACHE-001 : corrections et relance

- **Date et journée :** 25/11/2026, 14:19–14:27 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** obtenir une mesure valide.
- **Travail réalisé et outils utilisés :** état initial demandé, corrections et relance unique approuvés par Elie Chahoud ; diagnostic, code et exécution avec Claude Code.
- **Expérience ou contrôle effectué :** clé C2, garde-fou et masquage testés ; veille contrôlée.
- **Versions et liens vers les fichiers/résultats :** v0.3 ; `E5-cache-rerun/`.
- **Résultat et analyse critique :** un lancement échoué avant l'expérience, puis 43 exécutions en 140 s ; 156 tests E5 réussis. Règle satisfaite par C1–C3 ; code E2/E3 absent de la clé C2 et contrôle de l'instantané non chronométré.
- **Décision ou adaptation :** aucune intégration.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté.
- **Prochaine étape :** rapport individuel.

## 15. 25/11/2026 - Audit et rapport individuel

- **Date et journée :** 25/11/2026, 14:27–14:45 (confirmée) ; journée inconnue.
- **Question ou objectif personnel :** documenter l'état actuel sans le surestimer.
- **Travail réalisé et outils utilisés :** plan, attributions et limites approuvés par Elie Chahoud ; audit et rédaction avec Claude Code.
- **Expérience ou contrôle effectué :** agrégats recalculés ; chiffres principaux et empreintes comparés aux preuves.
- **Versions et liens vers les fichiers/résultats :** `73478fd`, travail non commité ; `reports/individual/E5-application-passage-echelle-rapport-final.md`.
- **Résultat et analyse critique :** 156 tests E5, 379 dans le dépôt (hors `torch`) ; médiane reprise à 100,40 s ; 11 incohérences consignées.
- **Décision ou adaptation :** intégration en attente, §13 du rapport réservé.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté.
- **Prochaine étape :** journal, puis phase d'intégration.

## 16. 28/11/2026 - Intégration à l'application de l'équipe 5 (branche `dev`)

- **Date et journée :** 28/11/2026 (confirmée).
- **Question ou objectif personnel :** brancher la couche réseau et lots sur l'application terminée par l'équipe, sans modifier aucun fichier d'un autre membre.
- **Travail réalisé et outils utilisés :** audit en lecture seule de `dev` (`18788a3`, 216 commits depuis `73478fd`), puis intégration approuvée par Elie Chahoud ; code, tests et mesures avec Claude Code. Branche personnelle `Team5-elie-passage-echelle` créée depuis `origin/dev`.
- **Expérience ou contrôle effectué :** mon `service.py` entrait en collision avec celui de l'interface (Sandra, Emmanuelle) : contenu déplacé dans `orchestration.py`, `service.py` restauré tel que sur `dev`. Adaptateurs branchés sur les fonctions de l'interface (`published_history`, `validate_forecast`, `archived_forecasts`, `MLP_MODEL_IDS`). Tests d'équivalence sur données réelles : avec HGB, MLP A et les archives adapté/gelé, prévisions identiques à celles de l'interface ; avec Chronos-2 à la demande, prévisions égales à une tolérance absolue de 1e-6 près.
- **Versions et liens vers les fichiers/résultats :** routage `e5-routing-v0.4` ; `reports/experiments/E5-couverture-dev/`, `E5-workflow-demo-dev/` ; `src/app/coverage_app.py`.
- **Résultat et analyse critique :** suite complète du dépôt : 740 réussis, 0 échec, 1 sauté ; Ruff sans erreur sur mes fichiers. Couverture à budget 168 h : 100, 98 et 107 compteurs complets sur 113 selon l'origine (contre 95, 93 et 92), dont 5, 5 et 15 nouveaux sites (contre 0) ; les 75 cas `unavailable` deviennent `complete` avec Chronos-2 adapté v2, gain dû surtout à l'installation du groupe `dl` et au branchement de l'adaptation. Un défaut réel corrigé (lecture d'une archive E3 par ordre de fichier, qui aurait servi « adapté v1 » à la place de « gelé »). Le compteur « 39 quai François Mauriac », signalé dans `src/app/README.md` §8, est refusé par le contrôle de fraîcheur (`stale_history`, 1320 h). Restent ouverts : I1 (R4 et R5 incohérents entre couverture et routage seul), absence de mise en veille non vérifiée pour la durée de 235,4 s, prévisions de l'origine 12/11 produites pendant la période de test (sans observations révélées ni scores).
- **Décision ou adaptation :** HGB placé en tête des sites connus (choix par défaut d'E2 et de l'interface) ; Chronos-2 adapté v2 en tête des nouveaux sites (choix d'E3). Couverture visible via une application séparée, l'interface principale n'étant pas la mienne. Six imprécisions du §13 relevées lors de l'audit final et corrigées dans le rapport.
- **Partenaire, retour reçu et usage vérifié :** aucun documenté (aucun contact pris pendant cette phase).
- **Prochaine étape :** validation par Elie Chahoud, commit sur la branche personnelle, puis proposition à l'équipe.

## Contributions d'autrui et éléments à compléter

- **E1 :** données, inventaire, instantané `hist-20261117` et contexte. **E2 :** références, HGB, MLP A/B, chargeur et `predict_24h`. **E3 :** Chronos-2 gelé et adapté v2, prévisions archivées. **E4 :** cas, protocole et cadre d'évaluation.
- **Autres membres E5 (réutilisés sans modification lors de l'intégration du 28/11) :** interface Streamlit et `src/app/service.py` (Sandra Oubakouk, Emmanuelle Nguyen), évaluation E4 dans l'interface (Giovanni, Sandra Oubakouk), guide de l'application `src/app/README.md` (plusieurs auteurs, dont la section « Validation E5 » de Lynn), squelette du dépôt (Emmanuelle Nguyen).
- **Présentation et preuves :** [elie-chahoud-README.md](elie-chahoud-README.md).
- **À compléter par Elie Chahoud :** dates J1–J3, période 10–24/11, retours de partenaires.
