"""Vue « Couverture du réseau » (E5, application et passage à l'échelle).

Application Streamlit **séparée** de l'interface principale (``streamlit_app.py``, qui
n'est pas modifiée) : elle rend visibles les sorties de ``coverage_report`` pour tout le
réseau, par origine et par budget local.

Lancement, depuis la racine du dépôt ::

    uv run --locked --group dl python -m streamlit run src/app/coverage_app.py

Les résultats sont lus dans ``reports/experiments/<dossier>/`` (produits par
``python -m src.app.coverage_report``). La carte utilise l'inventaire E1 de
``data/processed/<snapshot>/counters.csv`` s'il est extrait ; sinon elle est omise.
Rien n'est recalculé ici : la page affiche des mesures déjà enregistrées, avec leur
provenance (manifeste).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "reports" / "experiments"
DEFAULT_RUNS = ("E5-couverture-dev", "E5-couverture")

STATUS_LABELS = {
    "complete": "Prévision complète",
    "fallback_complete": "Complète (méthode de repli)",
    "partial": "Prévision partielle",
    "supported": "Éligible (non calculée)",
    "unavailable": "Aucune prévision complète",
    "error": "Erreur",
    "no_available_method": "Aucune méthode disponible",
    "insufficient_history": "Historique insuffisant",
    "stale_history": "Mesures trop anciennes",
    "data_unavailable": "Aucune mesure dans le support",
    "inventory_only": "Inventaire seulement",
    "out_of_scope": "Hors périmètre",
}
STATUS_COLORS = {
    "complete": "#087f73",
    "fallback_complete": "#3a9e8f",
    "partial": "#a45609",
    "supported": "#245dbb",
    "unavailable": "#b3261e",
    "error": "#7a1b14",
    "no_available_method": "#8a8a8a",
    "insufficient_history": "#c98a2b",
    "stale_history": "#d9a441",
    "data_unavailable": "#9c7a4a",
    "inventory_only": "#b0b0b0",
    "out_of_scope": "#d0d0d0",
}
SUCCESS = ("complete", "fallback_complete")
SCENARIO_LABELS = {"known_site": "Site connu (E2)", "new_site": "Nouveau site (E3)"}
FUNNEL = [
    ("inventoried", "Inventoriés"),
    ("in_history", "Présents dans l'historique"),
    ("measured_history", "Avec mesures publiées"),
    ("sufficient_history", "Historique suffisant"),
    ("fresh_history", "Mesures récentes"),
    ("method_eligible", "Au moins une méthode éligible"),
    ("forecast_complete", "Prévision 24 h complète"),
]


# ------------------------------------------------------------------------ données


def available_runs(root: Path | None = None) -> list[str]:
    """Dossiers de résultats de couverture présents, les plus récents d'abord."""
    root = RESULTS if root is None else root
    runs = [p.name for p in root.glob("E5-couverture*") if (p / "coverage_details.csv").is_file()]
    preferred = [name for name in DEFAULT_RUNS if name in runs]
    return preferred + sorted(set(runs) - set(preferred))


def load_run(folder: Path) -> dict:
    """Lire détails, synthèse, raisons et manifeste d'un calcul de couverture."""
    details = pd.read_csv(folder / "coverage_details.csv", dtype={"counter_id": "string"})
    summary = pd.read_csv(folder / "coverage_summary.csv")
    reasons = pd.read_csv(folder / "coverage_reasons.csv")
    manifest_path = folder / "coverage_manifest.json"
    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    )
    return {"details": details, "summary": summary, "reasons": reasons, "manifest": manifest}


def view(details: pd.DataFrame, origin: str, budget: int) -> pd.DataFrame:
    """Une ligne par compteur : sites connus (sans budget) et nouveaux sites au budget choisi."""
    rows = details.loc[details["origin"].eq(origin)]
    budgets = pd.to_numeric(rows["local_budget_hours"], errors="coerce")
    keep = rows["scenario"].ne("new_site") | budgets.eq(budget)
    return rows.loc[keep].drop_duplicates("counter_id").reset_index(drop=True)


def funnel(summary: pd.DataFrame, origin: str, budget: int, scope: str) -> pd.DataFrame:
    """Entonnoir de couverture (effectifs et taux) pour une origine, un budget, un périmètre."""
    rows = summary.loc[
        summary["origin"].eq(origin)
        & summary["view_budget_hours"].eq(budget)
        & summary["scope"].eq(scope)
    ].set_index("indicator")
    out = []
    for key, label in FUNNEL:
        if key in rows.index:
            row = rows.loc[key]
            out.append(
                {
                    "étape": label,
                    "compteurs": int(row["numerator"]),
                    "sur": int(row["denominator"]),
                    "taux": float(row["rate"]),
                }
            )
    return pd.DataFrame(out)


def status_counts(rows: pd.DataFrame) -> pd.DataFrame:
    """Compteurs par statut et par scénario, libellés lisibles."""
    table = rows.groupby(["coverage_status", "scenario"], dropna=False).size().reset_index(name="n")
    table["statut"] = table["coverage_status"].map(STATUS_LABELS).fillna(table["coverage_status"])
    table["scénario"] = table["scenario"].map(SCENARIO_LABELS).fillna("Hors périmètre")
    return table


def with_locations(rows: pd.DataFrame, snapshot_id: str | None) -> pd.DataFrame | None:
    """Joindre les coordonnées de l'inventaire E1 ; ``None`` si l'instantané n'est pas extrait."""
    if not snapshot_id:
        return None
    path = ROOT / "data" / "processed" / snapshot_id / "counters.csv"
    if not path.is_file():
        return None
    counters = pd.read_csv(path, dtype={"counter_id": "string"})
    columns = [c for c in ("counter_id", "counter_name", "latitude", "longitude") if c in counters]
    located = rows.merge(counters[columns], on="counter_id", how="left")
    located["latitude"] = pd.to_numeric(located["latitude"], errors="coerce")
    located["longitude"] = pd.to_numeric(located["longitude"], errors="coerce")
    return located.dropna(subset=["latitude", "longitude"])


# ------------------------------------------------------------------------ affichage


def main() -> None:
    import plotly.express as px
    import streamlit as st

    st.set_page_config(page_title="ParisPulse · Couverture", layout="wide")
    st.title("Couverture du réseau")
    st.caption(
        "Pour chaque compteur : peut-on produire une prévision des 24 prochaines heures, "
        "avec quelle méthode, et sinon pourquoi. Mesures enregistrées par "
        "`src.app.coverage_report` ; rien n'est recalculé sur cette page."
    )

    runs = available_runs()
    if not runs:
        st.warning(
            "Aucun résultat de couverture trouvé dans reports/experiments/. "
            "Lancer `python -m src.app.coverage_report` (voir le README de l'application)."
        )
        return
    run_name = st.sidebar.selectbox("Calcul de couverture", runs)
    data = load_run(RESULTS / run_name)
    details, manifest = data["details"], data["manifest"]
    origins = sorted(details["origin"].dropna().unique())
    origin = st.sidebar.selectbox("Origine de la prévision (UTC)", origins, index=len(origins) - 1)
    budgets = sorted(
        pd.to_numeric(details["local_budget_hours"], errors="coerce").dropna().astype(int).unique()
    )
    budget = st.sidebar.selectbox(
        "Budget d'historique local (nouveaux sites)", budgets, index=len(budgets) - 1
    )
    scope = st.sidebar.radio(
        "Périmètre",
        ("in_scope", "inventory"),
        format_func=lambda s: "Compteurs du périmètre" if s == "in_scope" else "Tout l'inventaire",
    )

    rows = view(details, origin, int(budget))
    if scope == "in_scope":
        rows = rows.loc[rows["coverage_status"].ne("out_of_scope")]
    n = len(rows)
    ok = int(rows["coverage_status"].isin(SUCCESS).sum())
    eligible = int(pd.to_numeric(rows["n_eligible_methods"], errors="coerce").fillna(0).gt(0).sum())
    cols = st.columns(4)
    cols[0].metric("Compteurs", n)
    cols[1].metric("Avec une méthode éligible", eligible, f"{eligible / n:.0%}" if n else None)
    cols[2].metric("Prévision 24 h complète", ok, f"{ok / n:.0%}" if n else None)
    cols[3].metric("Sans prévision complète", n - ok)

    left, right = st.columns((3, 2))
    with left:
        st.subheader("Où le réseau perd des compteurs")
        steps = funnel(data["summary"], origin, int(budget), scope)
        if not steps.empty:
            figure = px.bar(
                steps,
                x="compteurs",
                y="étape",
                orientation="h",
                text=steps.apply(lambda r: f"{r['compteurs']} / {r['sur']}", axis=1),
                color_discrete_sequence=["#087f73"],
            )
            figure.update_layout(yaxis={"autorange": "reversed", "title": None}, height=360)
            st.plotly_chart(figure, use_container_width=True)
    with right:
        st.subheader("Statut par scénario")
        counts = status_counts(rows)
        figure = px.bar(
            counts,
            x="n",
            y="scénario",
            color="coverage_status",
            orientation="h",
            color_discrete_map=STATUS_COLORS,
            labels={"n": "compteurs", "coverage_status": "statut"},
            hover_data={"statut": True},
        )
        figure.for_each_trace(lambda t: t.update(name=STATUS_LABELS.get(t.name, t.name)))
        figure.update_layout(height=360, yaxis_title=None, legend_title=None)
        st.plotly_chart(figure, use_container_width=True)

    located = with_locations(rows, manifest.get("snapshot_id"))
    if located is not None and not located.empty:
        st.subheader("Carte")
        located["statut"] = located["coverage_status"].map(STATUS_LABELS)
        figure = px.scatter_map(
            located,
            lat="latitude",
            lon="longitude",
            color="coverage_status",
            color_discrete_map=STATUS_COLORS,
            hover_name="counter_name" if "counter_name" in located else "counter_id",
            hover_data={"statut": True, "selected_method": True, "reason": True},
            zoom=11,
            height=480,
        )
        figure.for_each_trace(lambda t: t.update(name=STATUS_LABELS.get(t.name, t.name)))
        figure.update_layout(map_style="open-street-map", margin={"l": 0, "r": 0, "t": 0, "b": 0})
        st.plotly_chart(figure, use_container_width=True)

    st.subheader("Raisons des refus")
    refused = rows.loc[~rows["coverage_status"].isin(SUCCESS)].copy()
    if refused.empty:
        st.success("Tous les compteurs du périmètre ont une prévision complète.")
    else:
        refused["raison"] = refused["reason"].fillna("").str.split(":").str[0].replace("", "—")
        st.dataframe(
            refused.groupby(["coverage_status", "raison"])
            .size()
            .reset_index(name="compteurs")
            .assign(statut=lambda t: t["coverage_status"].map(STATUS_LABELS))[
                ["statut", "raison", "compteurs"]
            ],
            hide_index=True,
            use_container_width=True,
        )

    with st.expander("Détail par compteur"):
        st.dataframe(
            rows[
                [
                    "counter_id", "scenario", "coverage_status", "selected_method",
                    "eligible_methods", "n_measured_hours", "history_age_hours", "reason",
                ]
            ],
            hide_index=True,
            use_container_width=True,
        )  # fmt: skip

    with st.expander("Provenance et hypothèses"):
        st.markdown(
            f"- Instantané : `{manifest.get('snapshot_id', '?')}` ({manifest.get('data_label', '?')})\n"
            f"- Routage : `{manifest.get('routing_version', '?')}` — "
            f"{manifest.get('routing_status', '?')}\n"
            f"- Seuil de fraîcheur : {manifest.get('max_history_age_hours', '?')} h "
            f"({manifest.get('freshness_status', '?')})\n"
            f"- Délai de publication : {manifest.get('publication_lag_hours', '?')} h\n"
            f"- Origines techniques (pas des cas E4) ; taux **mesurés** sur l'instantané, "
            f"pas des scores officiels E4.\n"
            f"- Commande : `{manifest.get('command', '?')}`"
        )


if __name__ == "__main__":
    main()
