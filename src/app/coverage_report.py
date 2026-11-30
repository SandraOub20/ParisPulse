"""Couverture reproductible du réseau E5 sur un instantané réel.

Commande (depuis la racine du dépôt) ::

    python -m src.app.coverage_report \
        --snapshot-zip livraison/hist-20261117.zip --snapshot-id hist-20261117 \
        --origins 2026-06-30T22:00:00+00:00 2026-08-31T22:00:00+00:00 \
                  2026-11-12T23:00:00+00:00 \
        --budgets 24 72 168 --out-dir reports/experiments/E5-couverture \
        --report-md reports/experiments/E5-couverture.md

Pour chaque origine : les sites connus et les compteurs hors périmètre sont évalués une
fois (le budget local ne les concerne pas) ; les nouveaux sites sont évalués pour chaque
budget local. Chaque « vue réseau » (origine × budget) contient ainsi **tous** les
compteurs inventoriés. Les prévisions sont réellement calculées par le routage
(``compute_forecasts``), sauf option ``--no-forecasts``.

Sorties (aucune donnée de comptage recopiée) :
- ``coverage.csv``          : format exact de doc/templates/coverage.csv ;
- ``coverage_details.csv``  : tous les niveaux par cas (historique, fraîcheur, méthodes) ;
- ``coverage_summary.csv``  : indicateurs par origine × budget, deux dénominateurs ;
- ``coverage_reasons.csv``  : refus et échecs regroupés par statut et raison ;
- ``coverage_manifest.json``: paramètres, versions, empreintes de l'instantané ;
- rapport Markdown facultatif (``--report-md``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import tempfile
import time
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pandas as pd

from src.app import coverage, orchestration, routing, v1_service

SNAPSHOT_FILES = ("counters.csv", "inventory_quality.csv", "counts.csv")
INDICATOR_ORDER = [
    "inventoried",
    "in_history",
    "measured_history",
    "sufficient_history",
    "fresh_history",
    "method_eligible",
    "method_eligible_on_demand",
    "forecast_complete",
    "forecast_complete_among_eligible",
]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


@contextmanager
def snapshot_directory(
    snapshot_dir: Path | None, snapshot_zip: Path | None, snapshot_id: str
) -> Iterator[Path]:
    """Dossier de l'instantané ; une archive est extraite dans un dossier temporaire."""
    if snapshot_dir is not None:
        yield Path(snapshot_dir)
        return
    if snapshot_zip is None:
        raise ValueError("--snapshot-dir ou --snapshot-zip est obligatoire")
    with (
        tempfile.TemporaryDirectory(prefix="e5-coverage-") as tmp,
        zipfile.ZipFile(snapshot_zip) as archive,
    ):
        prefix = f"data/processed/{snapshot_id}/"
        for name in SNAPSHOT_FILES:
            archive.extract(prefix + name, tmp)
        yield Path(tmp) / prefix


def load_snapshot(snapshot_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Inventaire (lecteur V1 existant, rôles E1) et historique complet, dates en UTC."""
    inventory = v1_service.load_inventory(Path(snapshot_dir))
    history = pd.read_csv(
        Path(snapshot_dir) / "counts.csv",
        usecols=v1_service.COUNT_INPUT_COLUMNS,
        dtype={"counter_id": "string"},
    )
    for column in ("timestamp", "interval_end"):
        history[column] = pd.to_datetime(history[column], utc=True, format="ISO8601")
    return inventory, history


def _is_new_site(inventory: pd.DataFrame) -> pd.Series:
    roles = inventory["site_role"].astype("string").fillna("")
    return roles.map(lambda r: coverage.SCENARIO_BY_ROLE.get(r) == "new_site").astype(bool)


def network_coverage(
    inventory: pd.DataFrame,
    history: pd.DataFrame,
    origins: list[pd.Timestamp],
    budgets: list[int],
    *,
    data_label: str,
    snapshot_id: str,
    max_history_age_hours: int | None,
    publication_lag_hours: int | None,
    compute_forecasts: bool,
) -> dict[str, pd.DataFrame]:
    """Calculer cas, indicateurs et raisons pour chaque origine × budget local."""
    new_mask = _is_new_site(inventory)
    others, new_sites = inventory.loc[~new_mask], inventory.loc[new_mask]
    common = {
        "data_label": data_label,
        "snapshot_id": snapshot_id,
        "publication_lag_hours": publication_lag_hours,
        "compute_forecasts": compute_forecasts,
        "max_history_age_hours": max_history_age_hours,
    }
    details, summaries, reasons = [], [], []
    for origin in origins:
        base = coverage.compute_coverage(others, history, origin, local_budget_hours=None, **common)
        details.append(base.counters)
        for budget in budgets:
            new = coverage.compute_coverage(
                new_sites, history, origin, local_budget_hours=budget, **common
            )
            details.append(new.counters)
            view = pd.concat([base.counters, new.counters], ignore_index=True)
            labels = {"origin": origin.isoformat(), "view_budget_hours": budget}
            summaries.append(coverage.summarize(view, compute_forecasts).assign(**labels))
            reasons.append(coverage.reasons_table(view).assign(**labels))
    detail = pd.concat(details, ignore_index=True)
    summary = pd.concat(summaries, ignore_index=True)
    summary = summary[["origin", "view_budget_hours", *coverage.summarize(detail.iloc[0:0], False)]]
    reason = pd.concat(reasons, ignore_index=True)
    reason = reason[["origin", "view_budget_hours", *coverage.reasons_table(detail.iloc[0:0])]]
    return {
        "details": detail,
        "contract": coverage.to_contract_frame(detail, snapshot_id),
        "summary": summary,
        "reasons": reason,
    }


def _pct(num: Any, den: Any) -> str:
    if pd.isna(num) or not den:
        return "non mesuré" if pd.isna(num) else f"{int(num)} / 0"
    return f"{int(num)} / {int(den)} ({100 * num / den:.1f} %)"


def render_markdown(result: dict[str, pd.DataFrame], manifest: dict[str, Any]) -> str:
    """Rapport court, entièrement généré à partir des fichiers produits."""
    summary, reasons, contract = result["summary"], result["reasons"], result["contract"]
    real = manifest["data_label"].startswith("real:")
    kind = "Données réelles" if real else "DONNÉES SYNTHÉTIQUES (test, aucune valeur réelle)"
    lines = [
        "# E5-COUV-001 - Couverture reproductible du réseau",
        "",
        f"> **{kind}** (`{manifest['data_label']}`) : instantané `{manifest['snapshot_id']}` "
        f"({manifest['n_inventoried']} compteurs inventoriés). Origines **techniques** "
        "choisies par E5 : ce ne sont pas des cas officiels E4 et aucun score n'est calculé.",
        "> Rapport généré par `python -m src.app.coverage_report` ; ne pas l'éditer à la main.",
        "",
        "## Paramètres",
        "",
        "| Paramètre | Valeur |",
        "|---|---|",
        f"| Routage | `{manifest['routing_version']}` ({manifest['routing_status']}) |",
        f"| Seuil de fraîcheur | {manifest['max_history_age_hours']} h "
        f"({manifest['freshness_status']}) |",
        f"| Latence de publication simulée | {manifest['publication_lag_hours']} h |",
        f"| Budgets locaux (nouveaux sites) | {', '.join(map(str, manifest['budgets']))} h |",
        f"| Prévisions calculées | {'oui' if manifest['forecasts_computed'] else 'non'} |",
        f"| Origines | {', '.join(manifest['origins'])} |",
        f"| Empreinte `counts.csv` | `{manifest['sha256'].get('counts.csv', '')[:16]}…` |",
        "",
        "## Méthode",
        "",
        "- Chaque compteur inventorié est classé par niveaux successifs : inventorié → "
        "présent dans l'historique → au moins une mesure publiée avant la coupure → "
        "historique suffisant (seuils déclarés par E2/E3) → historique **récent** (seuil "
        "provisoire) → au moins une méthode éligible → prévision de 24 h **réellement "
        "calculée**. L'éligibilité n'est jamais comptée comme un succès.",
        "- Sites connus et compteurs hors périmètre : évalués une fois par origine (budget "
        "sans objet). Nouveaux sites : évalués pour chaque budget local. Chaque vue "
        "(origine × budget) contient tous les compteurs inventoriés.",
        "- Deux dénominateurs : **inventaire complet** et **compteurs dans le périmètre** "
        "(dotés d'un scénario). Aucun compteur n'est retiré : les compteurs hors périmètre "
        "restent comptés dans l'inventaire et apparaissent dans les raisons.",
        "- Statuts hors liste du contrat (ajouts E5) : "
        + ", ".join(f"`{s}`" for s in manifest["non_contract_statuses"])
        + ".",
        "",
        "## Résultats par origine",
        "",
    ]
    for origin in manifest["origins"]:
        lines += [f"### Origine {origin}", ""]
        header = "| Indicateur | Dénominateur |" + "".join(
            f" budget {b} h |" for b in manifest["budgets"]
        )
        lines += [header, "|---|---|" + "---|" * len(manifest["budgets"])]
        sub = summary.loc[summary["origin"] == origin]
        for scope in ("inventory", "in_scope"):
            for name in INDICATOR_ORDER:
                cells = []
                for budget in manifest["budgets"]:
                    row = sub.loc[
                        (sub["view_budget_hours"] == budget)
                        & (sub["scope"] == scope)
                        & (sub["indicator"] == name)
                    ].iloc[0]
                    cells.append(_pct(row["numerator"], row["denominator"]))
                den = (
                    "éligibles"
                    if name == "forecast_complete_among_eligible"
                    else ("inventaire" if scope == "inventory" else "périmètre")
                )
                if scope == "in_scope" and name == "forecast_complete_among_eligible":
                    continue  # identique au dénominateur « éligibles » déjà affiché
                lines.append(f"| `{name}` | {den} | " + " | ".join(cells) + " |")
        lines.append("")
        rs = reasons.loc[reasons["origin"] == origin]
        if not rs.empty:
            lines += [
                "Compteurs non couverts (statut, scénario, raison) :",
                "",
                "| Statut | Scénario | Raison | "
                + " | ".join(f"budget {b} h" for b in manifest["budgets"])
                + " |",
                "|---|---|---|" + "---|" * len(manifest["budgets"]),
            ]
            pivot = rs.pivot_table(
                index=["coverage_status", "scenario", "reason_code"],
                columns="view_budget_hours",
                values="n_counters",
                aggfunc="sum",
                fill_value=0,
            )
            for (status, scenario, code), counts in pivot.iterrows():
                cells = [str(int(counts.get(b, 0))) for b in manifest["budgets"]]
                lines.append(f"| `{status}` | {scenario} | `{code}` | " + " | ".join(cells) + " |")
            lines.append("")

    status_counts = contract["coverage_status"].value_counts().sort_index()
    lines += [
        "## Fichier contractuel `coverage.csv`",
        "",
        f"{len(contract)} lignes (une par cas technique), colonnes exactes du gabarit "
        "`doc/templates/coverage.csv`. Répartition des statuts :",
        "",
        "| Statut | Cas |",
        "|---|---:|",
        *[f"| `{s}` | {n} |" for s, n in status_counts.items()],
        "",
        *_status_contract_section(status_counts),
        *_budget_effect_section(result["details"], manifest),
        *_provisional_section(manifest),
        "## Limites",
        "",
        "- Origines techniques, pas des cas E4 ; une origine dans la période de test E4 "
        "décrit seulement la disponibilité des données, aucun score n'est calculé.",
        "- Seuil de fraîcheur provisoire, non validé scientifiquement.",
        "- Méthodes réellement exécutées : référence E2 pour les sites connus (MLP non "
        "branché). Nouveaux sites : Chronos non installé et prévisions E3 enregistrées "
        "indexées par cas E4 ; elles ne correspondent pas aux identifiants techniques, d'où "
        "l'absence de prévision calculée pour ces sites.",
        "- `fallback_complete` pour les sites connus signifie que la méthode préférée "
        "(MLP E2) n'est pas disponible ; la prévision vient de la référence E2.",
        "",
    ]
    return "\n".join(lines)


def _status_contract_section(status_counts: pd.Series) -> list[str]:
    """Relation des statuts E5 avec la liste du contrat (aucune correspondance appliquée)."""
    lines = [
        "## Statuts E5 et contrat partagé",
        "",
        "`coverage.csv` garde le statut E5 explicite. La colonne « statut du contrat le plus "
        "proche » est une **proposition à faire valider par E4**, non appliquée ; "
        "`doc/CONTRATS.md` n'est pas modifié.",
        "",
        "| Statut E5 | Statut du contrat le plus proche (proposition) | Signification | Cas ici |",
        "|---|---|---|---:|",
    ]
    for status, (closest, meaning) in coverage.STATUS_CONTRACT_NOTES.items():
        target = f"`{closest}`" if closest else "aucun équivalent"
        count = int(status_counts.get(status, 0))
        lines.append(f"| `{status}` | {target} | {meaning} | {count} |")
    return [*lines, ""]


def _all_precomputed(names: list[str]) -> bool:
    """Vrai si toutes les méthodes éligibles lisent des prévisions E3 enregistrées."""
    infos = [orchestration.get_method_info(name) for name in names if name]
    return bool(infos) and all(
        info is not None and info.mode == orchestration.PRECOMPUTED for info in infos
    )


def _budget_effect_section(details: pd.DataFrame, manifest: dict[str, Any]) -> list[str]:
    """Effet du budget local sur les nouveaux sites, établi uniquement à partir des sorties."""
    budgets = manifest["budgets"]
    lines = ["## Effet du budget local (nouveaux sites)", ""]
    new = details.loc[details["scenario"] == "new_site"].copy()
    if new.empty or len(budgets) < 2:
        return [*lines, "Sans objet : aucun nouveau site ou un seul budget.", ""]
    new["local_budget_hours"] = pd.to_numeric(new["local_budget_hours"]).astype(int)
    lines += [
        "| Origine | Statut | Compteurs | Heures mesurées dans le support, par budget | "
        "Méthodes éligibles | Raison |",
        "|---|---|---:|---|---|---|",
    ]
    differing_total = 0
    for origin, group in new.groupby("origin", sort=True):
        by_budget = group.pivot_table(
            index="counter_id",
            columns="local_budget_hours",
            values="coverage_status",
            aggfunc="first",
        )
        differing_total += int((by_budget.nunique(axis=1) > 1).sum())
        ref = group.loc[group["local_budget_hours"] == budgets[0]]
        for status, rows in ref.groupby("coverage_status"):
            ids = set(rows["counter_id"])
            sub = group.loc[group["counter_id"].isin(ids)]
            hours = []
            for b in budgets:
                h = pd.to_numeric(sub.loc[sub["local_budget_hours"] == b, "n_measured_hours"])
                lo, hi = int(h.min()), int(h.max())
                hours.append(f"{b} h : {lo}" if lo == hi else f"{b} h : {lo}–{hi}")
            methods = sorted(set(sub["eligible_methods"].dropna())) or ["aucune"]
            codes = sorted({coverage._reason_code(r) for r in sub["reason"].dropna()})
            lines.append(
                f"| {origin} | `{status}` | {len(ids)} | {' ; '.join(hours)} | "
                f"{', '.join(methods)} | {', '.join(f'`{c}`' for c in codes)} |"
            )
    lines.append("")
    lines.append(f"Compteurs dont le statut change selon le budget : **{differing_total}**.")
    lines.append("")
    data_rows = new.loc[new["coverage_status"] == coverage.STATUS_DATA_UNAVAILABLE]
    if not data_rows.empty and pd.to_numeric(data_rows["n_measured_hours"]).eq(0).all():
        lines.append(
            f"- `data_unavailable` : aucune heure mesurée dans le support, même avec le plus "
            f"grand budget ({max(budgets)} h) ; augmenter le budget ne change rien."
        )
    unavailable = new.loc[new["coverage_status"] == coverage.STATUS_UNAVAILABLE]
    only_precomputed = (
        unavailable["eligible_methods"]
        .fillna("")
        .map(lambda names: _all_precomputed(names.split(";")))
        .all()
    )
    no_saved = unavailable["reason"].str.contains("no_precomputed_result", na=False).all()
    if not unavailable.empty and only_precomputed and no_saved:
        lines.append(
            "- `unavailable` : le nombre d'heures mesurées suit bien le budget, mais la seule "
            "méthode éligible est la lecture des prévisions E3 enregistrées, qui n'utilise "
            "pas l'historique fourni et ne contient aucun résultat pour ces identifiants de "
            "cas techniques (`no_precomputed_result`). Les méthodes qui exploiteraient le "
            "support (Chronos-2 à la demande, adaptation) ne sont pas exécutables ici. Le "
            "budget modifie donc l'entrée, mais aucune méthode exécutée ne l'utilise."
        )
    return [*lines, ""]


def _provisional_section(manifest: dict[str, Any]) -> list[str]:
    """Distinguer hypothèses provisoires, valeurs déclarées par les équipes et mesures."""
    from src.common.config import load_config

    protocol_status = (load_config().get("protocol") or {}).get("status", "inconnu")
    return [
        "## Hypothèses provisoires et résultats mesurés",
        "",
        "| Élément | Valeur | Statut |",
        "|---|---|---|",
        f"| Ordre des méthodes (routage) | `{manifest['routing_version']}` | provisoire, non "
        "validé par E4 (pas encore fondé sur des scores) |",
        f"| Seuil de fraîcheur | {manifest['max_history_age_hours']} h | provisoire E5, non "
        "validé scientifiquement |",
        f"| Historique minimal E3 | {routing.E3_MIN_SUPPORT_HOURS} h | provisoire E5 (E3 "
        "n'a pas déclaré de minimum) |",
        f"| Historique minimal E2 | {routing.e2_min_history_hours()} h | dérivé du décalage "
        "saisonnier déclaré par E2 (`baseline.SEASONAL_LAG`) |",
        f"| Latence de publication | {manifest['publication_lag_hours']} h | hypothèse de la "
        f"configuration commune ; protocole au statut `{protocol_status}` |",
        "| Origines | techniques | choix E5, pas des cas E4 |",
        "| Effectifs et taux de couverture | ci-dessus | **mesurés** sur l'instantané, "
        "reproductibles (empreintes dans le manifeste) |",
        "",
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--snapshot-dir", type=Path)
    source.add_argument("--snapshot-zip", type=Path)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument(
        "--data-label", help="défaut : real:<snapshot-id> ; « synthetic:… » pour un test"
    )
    parser.add_argument("--origins", nargs="+", required=True)
    parser.add_argument("--budgets", nargs="+", type=int, default=[24, 72, 168])
    parser.add_argument(
        "--max-history-age-hours",
        type=int,
        default=routing.MAX_HISTORY_AGE_HOURS,
        help="seuil de fraîcheur provisoire ; 0 ou moins désactive le contrôle",
    )
    parser.add_argument("--publication-lag-hours", type=int)
    parser.add_argument("--no-forecasts", action="store_true")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--report-md", type=Path)
    args = parser.parse_args(argv)

    origins = [pd.Timestamp(o).tz_convert("UTC") for o in args.origins]
    max_age = args.max_history_age_hours if args.max_history_age_hours > 0 else None
    started = time.perf_counter()
    with snapshot_directory(args.snapshot_dir, args.snapshot_zip, args.snapshot_id) as snap:
        hashes = {name: _sha256(snap / name) for name in SNAPSHOT_FILES}
        inventory, history = load_snapshot(snap)
    lag = args.publication_lag_hours
    data_label = args.data_label or f"real:{args.snapshot_id}"
    result = network_coverage(
        inventory,
        history,
        origins,
        args.budgets,
        data_label=data_label,
        snapshot_id=args.snapshot_id,
        max_history_age_hours=max_age,
        publication_lag_hours=lag,
        compute_forecasts=not args.no_forecasts,
    )
    statuses = set(result["contract"]["coverage_status"])
    manifest = {
        "data_label": data_label,
        "snapshot_id": args.snapshot_id,
        "source": str(args.snapshot_zip or args.snapshot_dir).replace("\\", "/"),
        "sha256": hashes,
        "n_inventoried": len(inventory),
        "origins": [o.isoformat() for o in origins],
        "budgets": args.budgets,
        "max_history_age_hours": max_age,
        "freshness_status": routing.FRESHNESS_STATUS,
        "routing_version": routing.ROUTING_VERSION,
        "routing_status": routing.ROUTING_STATUS,
        "publication_lag_hours": lag if lag is not None else routing._publication_lag(),
        "forecasts_computed": not args.no_forecasts,
        "protocol_id": coverage.TECHNICAL_PROTOCOL_ID,
        "contract_columns": coverage.CONTRACT_COLUMNS,
        "non_contract_statuses": sorted(statuses - set(coverage.CONTRACT_STATUSES)),
        "n_contract_rows": len(result["contract"]),
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "command": "python -m src.app.coverage_report " + " ".join(argv or sys.argv[1:]),
    }

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    result["contract"].to_csv(out / "coverage.csv", index=False)
    result["details"].to_csv(out / "coverage_details.csv", index=False)
    result["summary"].to_csv(out / "coverage_summary.csv", index=False)
    result["reasons"].to_csv(out / "coverage_reasons.csv", index=False)
    (out / "coverage_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if args.report_md:
        args.report_md.write_text(render_markdown(result, manifest), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("n_contract_rows", "elapsed_seconds")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
