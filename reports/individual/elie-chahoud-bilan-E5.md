# Bilan de contribution – Team 5 | Mission E5 : Application et passage à l'échelle

**Elie Chahoud** · 28/11/2026 · Pull Request [#73](https://github.com/SandraOub20/ParisPulse/pull/73) vers `dev`

## 1. Contexte et objectif

La mission E5 répond à la question du sujet : « Comment transformer cette étude en outil
utilisable sur le réseau ? » (parcours complet, orchestration des calculs, couverture visible,
choix justifiés). Ma contribution est la **couche réseau et lots** : l'interface Streamlit de
l'équipe traite un cas à la fois ; mes modules traitent tous les compteurs avec les mêmes
moteurs E2/E3, les mêmes filtres d'historique et le même validateur, en appelant
`src/app/service.py` **sans le modifier**.

## 2. Travaux réalisés

- **Orchestration** : catalogue des méthodes E2/E3 et point d'entrée unique ; chaque résultat
  porte un statut et une raison, une heure non prévue reste vide (jamais zéro).
- **Routage** (v0.4, provisoire) : HGB puis références E2 pour les sites connus ; Chronos-2
  adapté v2, puis gelé, puis archives E3 pour les nouveaux sites.
- **Indisponibilités et replis** : méthode écartée avant calcul si l'historique est insuffisant
  ou trop ancien, ou si une entrée manque, avec une raison explicite.
- **Couverture du réseau** : calcul par origine et budget local, et vue Streamlit séparée.
- **Lots et performance** : traitement par lots et mesures d'attente et de mémoire.
- **Expériences** : comparaison de deux références E2 (E5-SELECT-001) et prototypes de cache
  isolés (E5-CACHE-001).
- **Tests et documentation** : tests unitaires et d'intégration sur données réelles, rapport
  technique, journal, preuves.

## 3. Résultats principaux

- **Tests** : suite complète du dépôt, 740 réussis, 0 échec, 1 sauté.
- **Couverture** (113 compteurs, budget local 168 h, trois origines techniques) : 95 / 93 / 92
  compteurs avec une prévision 24 h complète avant intégration, **100 / 98 / 107** après, dont
  5 / 5 / 15 nouveaux sites (aucun avant). Les **75 cas** auparavant `unavailable` sont devenus
  `complete`, avec Chronos-2 adapté v2.
- **Performance** : jusqu'à **26,1×** plus rapide en lot qu'en séquentiel (50 cas : 10,78 s
  contre 281,84 s en médiane), au prix d'environ quatre fois plus de mémoire. Mesure
  historique : routage v0.1, référence `weekly_naive`, une machine, une origine.
- **Sélection** : la médiane sur 4 semaines réduit la MAE macro de 2,73 vélos/h
  (IC 95 % [−3,22 ; −2,29]) par rapport à la valeur à J-7, mais surestime davantage.
- **Cohérence** : sur données réelles, prévisions identiques à celles de l'interface (HGB, MLP A,
  archives E3), égales à 1e-6 près pour Chronos-2.

**Limites.** Routage, seuils et statuts **provisoires**, non validés par E4 ni par le
professeur ; ces mesures ne sont pas des scores officiels E4. Une incohérence reste ouverte
(I1). Les prévisions de l'origine du 12/11 ont été produites pendant la période de test, sans
révéler les observations ni calculer de scores. Aucun retour de partenaire n'est documenté.

## 4. Livrables

- **Modules** (`src/app/`) : `orchestration`, `routing`, `coverage`, `coverage_report`,
  `coverage_app`, `batch`, `benchmark_scale`, `workflow`, `method_selection`,
  `cache_experiment`.
- **Tests** : 11 fichiers `tests/test_app_*.py`.
- **Documentation** (`reports/individual/`) : rapport technique
  `E5-application-passage-echelle-rapport-final.md`, journal `elie-chahoud.md`,
  présentation `elie-chahoud-README.md` ; preuves `reports/experiments/E5-*`.

## 5. Publication

| Élément | Valeur |
|---|---|
| Commit | `9d57b00` (70 fichiers, tous nouveaux ; aucun fichier existant modifié) |
| Pull Request | #73, de la branche `Team5-elie-passage-echelle` vers `dev` |
| URL | https://github.com/SandraOub20/ParisPulse/pull/73 |
| Statut | **Ouverte et fusionnable, en attente de revue et de fusion par l'équipe** |
