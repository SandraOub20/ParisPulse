# E5 – Application et passage à l'échelle (Elie Chahoud)

Mission confiée par le sujet à l'équipe 5 : « Comment transformer cette étude en outil
utilisable sur le réseau ? », avec pour attendus « parcours complet, orchestration des
calculs, couverture visible et choix justifiés ».

Ma part : la **couche réseau et lots**. L'interface Streamlit de l'équipe traite un cas à la
fois pour l'utilisateur ; mes modules traitent tous les compteurs avec les mêmes moteurs E2/E3,
les mêmes filtres d'historique et le même validateur que l'interface (`src/app/service.py`),
qu'ils appellent sans les modifier.

## Par où commencer

| Document | Contenu |
|---|---|
| [Rapport technique](E5-application-passage-echelle-rapport-final.md) | Architecture, routage, couverture, lots, expériences, limites ; **§13 : intégration à `dev`** |
| [Journal individuel](elie-chahoud.md) | Entrées datées (reconstruction rétrospective à partir du 25/11/2026), dont l'intégration du 28/11 |
| Preuves expérimentales | `reports/experiments/E5-*` (tableau ci-dessous) |

## Code (`src/app/`) et tests (`tests/test_app_*.py`)

| Module | Rôle |
|---|---|
| `orchestration.py` | Catalogue des méthodes E2/E3 et `request_forecast` : un statut et une raison, jamais une exception ni un zéro inventé |
| `routing.py` | Éligibilité (historique, fraîcheur, entrées), ordre de préférence v0.4 et replis expliqués |
| `coverage.py`, `coverage_report.py` | Couverture de tout le réseau, par origine et budget local, au format `doc/templates/coverage.csv` |
| `coverage_app.py` | Vue Streamlit séparée de la couverture (l'interface principale n'est pas modifiée) |
| `batch.py`, `benchmark_scale.py` | Traitement de nombreux cas et mesures d'attente et de mémoire |
| `workflow.py` | Parcours complet vérifié et expliqué, en ligne de commande |
| `method_selection.py`, `cache_experiment.py` | Outils des expériences E5-SELECT-001 et E5-CACHE-001 |

## Reproduire

Prérequis, comme pour l'application de l'équipe : `uv sync --locked --group dev --group dl`
et l'instantané E1 extrait à la racine (`livraison/hist-20261117.zip`, ou `./run.sh demo`).

```powershell
# Tests E5 (dont les tests d'intégration sur données réelles)
.venv\Scripts\python.exe -m pytest -q (Get-ChildItem tests\test_app_*.py).FullName

# Vue de la couverture du réseau
uv run --locked --group dl python -m streamlit run src/app/coverage_app.py

# Couverture du réseau (environ 4 minutes enregistrées sur la machine de mesure)
.venv\Scripts\python.exe -m src.app.coverage_report --snapshot-dir data/processed/hist-20261117 `
  --snapshot-id hist-20261117 --origins 2026-06-30T22:00:00+00:00 2026-08-31T22:00:00+00:00 `
  2026-11-12T23:00:00+00:00 --budgets 24 72 168 --out-dir <dossier> --report-md <fichier.md>
```

Les commandes exactes de chaque mesure figurent dans son manifeste (`coverage_manifest.json`
pour la couverture, `manifest.json` pour les autres).

## Preuves expérimentales (`reports/experiments/`)

| Preuve | État du code mesuré |
|---|---|
| `E5-couverture-dev.md`, `E5-couverture-dev/` | **Intégré** (`dev`, routage v0.4) |
| `E5-workflow-demo-dev.md`, `E5-workflow-demo-dev/` | **Intégré** (`dev`, routage v0.4) |
| `E5-couverture.md`, `E5-couverture/` | État initial (`73478fd`, v0.3), conservé pour comparaison |
| `E5-workflow-demo.md`, `E5-workflow-demo/` | État initial, conservé pour comparaison |
| `E5-SELECT-001.md`, `E5-selection/` | État initial ; compare deux références E2 fixes |
| `E5-CACHE-001.md`, `E5-cache/` (invalide), `E5-cache-rerun/` | État initial ; prototypes de cache isolés |
| `E5-scalabilite.md` et fichiers associés | État initial ; non relancé avec HGB |

## Résultats principaux (détail et limites : rapport §13)

- Couverture à budget 168 h : **100, 98 et 107 compteurs sur 113** reçoivent une prévision
  24 h complète selon l'origine (95, 93 et 92 avant intégration), dont 5, 5 et 15 nouveaux
  sites (aucun avant). Le gain sur les nouveaux sites vient surtout de Chronos-2 adapté v2,
  désormais installé et branché.
- Sur données réelles, mes modules donnent les mêmes prévisions que l'interface : identiques
  pour HGB, MLP A et les archives E3 ; égales à une tolérance absolue de 1e-6 près pour
  Chronos-2 à la demande.
- Un compteur arrêté depuis 1320 h (« 39 quai François Mauriac », 31/08) est refusé avec la
  raison `stale_history` au lieu de recevoir 24 heures de prévision.
- Suite complète du dépôt : 740 tests réussis, 0 échec, 1 sauté.

## Limites à connaître

- Routage, seuils et statuts **provisoires** : ni E4 ni le professeur ne les ont validés ;
  ces mesures ne sont pas des scores officiels E4.
- Incohérence I1 non corrigée : pour deux cas (R4, R5), la couverture refuse alors que le
  routage seul renvoie un échec.
- Les prévisions de l'origine 12/11/2026 ont été produites pendant la période de test final,
  sans révéler les observations ni calculer de scores.
- Durée de couverture enregistrée (235,4 s) : l'absence de mise en veille n'a pas été vérifiée.
- Aucun usage par un partenaire n'est documenté.

## Propriété

Sont les miens : les modules et tests E5 listés ci-dessus, les preuves `reports/experiments/E5-*`,
ce fichier, le journal et le rapport technique. Données, modèles, contrats, interface,
`service.py`, évaluation et export appartiennent à leurs équipes et membres respectifs ; ils
sont appelés sans modification. Claude Code a assisté le code, les tests, les mesures et la
rédaction ; voir l'attribution en tête du journal.
