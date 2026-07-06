from __future__ import annotations

import pandas as pd
import streamlit as st

from pdr_engine import run_pipeline


st.set_page_config(
    page_title="PDR Engine",
    page_icon="P",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def cached_pipeline(confidence_threshold: float, lookback_days: int, fallback_stockout_days: int):
    return run_pipeline(
        confidence_threshold=confidence_threshold,
        lookback_days=lookback_days,
        fallback_stockout_days=fallback_stockout_days,
    )


def _fmt_units(value, decimals: int = 0) -> str:
    try:
        if value is None or pd.isna(value):
            return "—"
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    if decimals <= 0:
        return f"{number:,.0f}"
    return f"{number:,.{decimals}f}"


def _fmt_percent(value) -> str:
    try:
        if value is None or pd.isna(value):
            return "—"
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    return f"{number:.1f}%"


def _fmt_currency(value) -> str:
    try:
        if value is None or pd.isna(value):
            return "—"
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    return f"${number:,.2f}"


def _table_or_message(df: pd.DataFrame | None, message: str) -> None:
    if df is None or df.empty:
        st.info(message)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


def _prepare_display_copy(df: pd.DataFrame) -> pd.DataFrame:
    display = df.copy()
    for column in display.columns:
        if pd.api.types.is_datetime64_any_dtype(display[column]):
            display[column] = display[column].dt.strftime("%Y-%m-%d")
    return display


def _render_hero() -> None:
    st.markdown(
        """
<style>
    .block-container { padding-top: 1.1rem; }
    .hero {
        padding: 1.35rem 1.45rem;
        border-radius: 22px;
        background: linear-gradient(135deg, #0f172a 0%, #1d4ed8 50%, #0ea5e9 100%);
        color: white;
        box-shadow: 0 12px 34px rgba(15, 23, 42, 0.18);
        margin-bottom: 1rem;
    }
    .hero h1, .hero h3, .hero p { margin: 0; }
    .hero .subtitle { opacity: 0.92; margin-top: 0.2rem; font-size: 1rem; }
    .hero .tagline { margin-top: 0.5rem; font-size: 1.02rem; max-width: 1000px; line-height: 1.5; }
    .hero .disclaimer { margin-top: 0.6rem; font-size: 0.85rem; opacity: 0.82; line-height: 1.45; }
</style>
""",
        unsafe_allow_html=True,
    )

    st.markdown(
        """
<div class="hero">
  <h1>PDR Engine</h1>
  <h3>Phantom-Demand Reconstructor</h3>
  <div class="subtitle">A mock-data demand-healing prototype that turns validated CPG deductions into stockout-aware planning signals.</div>
  <div class="tagline">It links finance evidence, operational shortage signals, and healed POS history into a finance-to-supply-chain trace a founder or CTO can understand in under two minutes.</div>
  <div class="disclaimer">Independent mock-data prototype. No external APIs, no real retailer data, and no claim of perfect forecasting.</div>
</div>
""",
        unsafe_allow_html=True,
    )


def _render_summary(summary: dict[str, object]) -> None:
    summary_text = (
        f"In this mock CPG window, PDR analyzed {_fmt_units(summary.get('total_deductions_analyzed'))} deductions, "
        f"reconstructed {_fmt_units(summary.get('total_phantom_demand_units_reconstructed'))} phantom-demand units, "
        f"healed {_fmt_units(summary.get('skus_with_healed_demand'))} SKU-retailer demand histories, and increased the next-cycle forecast "
        f"by {_fmt_units(summary.get('average_forecast_increase_after_healing'), decimals=1)} units on average."
    )
    st.info(summary_text)


def _render_metric_cards(summary: dict[str, object]) -> None:
    metric_rows = [
        ("Total deductions", _fmt_units(summary.get("total_deductions_analyzed"))),
        ("Reconstructable", _fmt_units(summary.get("reconstructable_operational_deductions"))),
        ("Ignored", _fmt_units(summary.get("deductions_ignored_correctly"))),
        ("Manual review", _fmt_units(summary.get("low_confidence_deductions_sent_to_manual_review"))),
        ("Phantom demand units", _fmt_units(summary.get("total_phantom_demand_units_reconstructed"))),
        ("Healed SKUs", _fmt_units(summary.get("skus_with_healed_demand"))),
        ("Avg forecast increase", _fmt_units(summary.get("average_forecast_increase_after_healing"), decimals=1)),
        ("Biggest plan correction", _fmt_units(summary.get("biggest_production_plan_correction"))),
    ]

    for row in [metric_rows[i : i + 4] for i in range(0, len(metric_rows), 4)]:
        cols = st.columns(len(row))
        for col, (label, value) in zip(cols, row):
            col.metric(label, value)


def _proof_section() -> None:
    st.subheader("What this demo proves")
    st.write(
        "A validated shortage, spoilage, damaged-goods, or OTIF deduction is not only a finance event. It can also be a supply-chain signal that POS demand was censored by a stockout. PDR shows how that signal can create an unconstrained demand adjustment and prevent the next forecast from treating stockout-driven zero sales as true low demand."
    )


def _style_intake_table(df: pd.DataFrame) -> pd.io.formats.style.Styler:
    def _decision_styles(series: pd.Series) -> list[str]:
        styles: list[str] = []
        for value in series.astype(str):
            if value == "reconstruct":
                styles.append("background-color: #dcfce7; color: #166534; font-weight: 700;")
            elif value == "manual_review_low_confidence":
                styles.append("background-color: #fef3c7; color: #92400e; font-weight: 700;")
            else:
                styles.append("background-color: #f3f4f6; color: #374151;")
        return styles

    styler = (
        df.style.hide(axis="index")
        .format(
            {
                "shorted_units": "{:,.0f}",
                "deduction_amount": lambda v: _fmt_currency(v),
                "confidence_score": "{:.0%}",
            }
        )
        .apply(_decision_styles, subset=["reconstruction_decision"])
    )
    return styler


def _render_deduction_intake_tab(deductions: pd.DataFrame) -> None:
    st.subheader("Deduction Intake")
    st.write(
        "Not every finance deduction should become a demand signal. Trade promotions and pricing mismatches are valid finance workflows, but they should not trigger stockout demand reconstruction."
    )

    cols = [
        "deduction_id",
        "retailer",
        "sku",
        "deduction_type",
        "deduction_status",
        "shorted_units",
        "deduction_amount",
        "confidence_score",
        "reconstruction_decision",
        "decision_reason",
    ]
    intake_df = deductions[cols].copy()
    if intake_df.empty:
        st.info("No deductions passed the current reconstruction threshold.")
        return

    st.dataframe(_style_intake_table(intake_df), use_container_width=True)


def _selected_pair_summary(selected: pd.DataFrame) -> tuple[str, str, str, str]:
    retailer = str(selected["retailer"].iloc[0]) if not selected.empty else "—"
    sku = str(selected["sku"].iloc[0]) if not selected.empty else "—"
    linked_ids = (
        selected["linked_deduction_id"]
        .replace("", pd.NA)
        .dropna()
        .astype(str)
        .unique()
        .tolist()
        if not selected.empty
        else []
    )
    linked_id_text = ", ".join(linked_ids) if linked_ids else "—"
    healed_units_added = 0.0
    if not selected.empty:
        healed_units_added = float((selected["healed_units_sold"] - selected["units_sold"]).sum())
    return retailer, sku, linked_id_text, _fmt_units(healed_units_added)


def _render_demand_healing_tab(adjustments: pd.DataFrame, healed: pd.DataFrame, pos_sales: pd.DataFrame) -> None:
    st.subheader("Demand Healing")
    if adjustments.empty:
        st.info("No demand adjustments were created under this configuration.")
        return

    st.write("Raw POS sales during stockout window vs healed demand history")
    st.dataframe(adjustments, use_container_width=True, hide_index=True)

    pair_labels = [f"{row.retailer} | {row.sku}" for row in adjustments.drop_duplicates(["retailer", "sku"]).itertuples(index=False)]
    if pair_labels:
        selected_label = st.selectbox("Inspect a SKU-retailer pair", pair_labels, index=0)
        retailer, sku = [part.strip() for part in selected_label.split("|")]
        selected = healed.loc[(healed["retailer"] == retailer) & (healed["sku"] == sku)].copy()

        if selected.empty:
            st.info("No demand adjustments were created under this configuration.")
            return

        st.markdown("**Selected pair**")
        c1, c2, c3, c4 = st.columns(4)
        display_retailer, display_sku, linked_id_text, healed_units_added = _selected_pair_summary(selected)
        c1.metric("Retailer", display_retailer)
        c2.metric("SKU", display_sku)
        c3.metric("Linked deduction ID", linked_id_text)
        c4.metric("Total healed units added", healed_units_added)

        chart_df = selected[["date", "units_sold", "healed_units_sold"]].set_index("date")
        st.line_chart(chart_df)
        st.caption("The healed line does not replace real sales. It adds back estimated censored demand only for the affected stockout window.")

        st.dataframe(selected, use_container_width=True, hide_index=True)

        raw_sample = pos_sales.loc[(pos_sales["retailer"] == retailer) & (pos_sales["sku"] == sku)].copy()
        with st.expander("Raw POS sample for the selected pair", expanded=False):
            _table_or_message(raw_sample, "No raw POS data found for the selected pair.")
    else:
        st.info("No demand adjustments were created under this configuration.")

    st.write("Healed POS history sample")
    _table_or_message(healed.loc[healed["is_healed"]].head(20), "No demand adjustments were created under this configuration.")


def _render_forecast_tab(forecast_df: pd.DataFrame) -> None:
    st.subheader("Forecast Impact")
    st.write("The goal is not to inflate demand. The goal is to avoid treating stockout-driven zero sales as true low demand.")

    if forecast_df.empty:
        st.info("No forecast impact found for the selected pair.")
        return

    display_forecast = _prepare_display_copy(forecast_df)
    for column in [
        "raw_forecast_units",
        "healed_forecast_units",
        "forecast_delta_units",
    ]:
        if column in display_forecast.columns:
            display_forecast[column] = display_forecast[column].apply(_fmt_units)
    if "forecast_delta_percent" in display_forecast.columns:
        display_forecast["forecast_delta_percent"] = display_forecast["forecast_delta_percent"].apply(_fmt_percent)

    display_forecast = display_forecast[
        [
            "retailer",
            "sku",
            "raw_forecast_units",
            "healed_forecast_units",
            "forecast_delta_units",
            "forecast_delta_percent",
            "production_plan_recommendation",
        ]
    ].copy()
    st.dataframe(display_forecast, use_container_width=True, hide_index=True)

    best_row = forecast_df.sort_values("forecast_delta_units", ascending=False).head(1)
    if not best_row.empty:
        best = best_row.iloc[0]
        if float(best.get("forecast_delta_units", 0) or 0) > 0:
            st.success(
                f"Largest planning correction: {best['retailer']} / {best['sku']} increased by {_fmt_units(best['forecast_delta_units'])} units."
            )


def _render_trace_tab(trace_df: pd.DataFrame) -> None:
    st.subheader("Finance-to-Supply-Chain Trace")
    st.info("This trace connects the finance workflow to the planning workflow: a validated operational deduction becomes a demand-healing signal.")

    st.markdown(
        """
Retailer deduction  
→ Deduction validation  
→ Operational deduction filter  
→ Baseline POS velocity  
→ Stockout duration estimate  
→ Phantom demand cap  
→ Healed demand history  
→ Raw vs healed forecast  
→ Production planning signal
"""
    )

    if trace_df.empty:
        st.info("No forecast impact found for the selected pair.")
    else:
        _table_or_message(trace_df, "No forecast impact found for the selected pair.")

    st.markdown(
        "**Why this matters**  \nWithout demand healing, a planning model may read a stockout as weak demand. That can reduce the next production plan, creating another shortage cycle. PDR demonstrates how validated deduction evidence can act as a signal to recover censored demand."
    )


def _render_export_tab(
    deductions: pd.DataFrame,
    adjustments: pd.DataFrame,
    healed: pd.DataFrame,
    forecast_df: pd.DataFrame,
    trace_df: pd.DataFrame,
    pos_sales: pd.DataFrame,
    shipments: pd.DataFrame,
) -> None:
    st.subheader("Data / Export")
    st.caption("Exports are included to make the PoC feel like a reviewable analytics workflow.")

    buttons = st.columns(5)
    button_specs = [
        ("Download deductions CSV", deductions, "deductions.csv"),
        ("Download demand adjustments CSV", adjustments, "demand_adjustments.csv"),
        ("Download healed POS history CSV", healed, "healed_pos_history.csv"),
        ("Download forecast comparison CSV", forecast_df, "forecast_comparison.csv"),
        ("Download trace table CSV", trace_df, "trace_table.csv"),
    ]
    for col, (label, frame, filename) in zip(buttons, button_specs):
        col.download_button(label, frame.to_csv(index=False).encode("utf-8"), filename, "text/csv")

    with st.expander("Raw deductions", expanded=False):
        _table_or_message(deductions.head(25), "No deductions passed the current reconstruction threshold.")

    with st.expander("POS sales sample", expanded=False):
        _table_or_message(pos_sales.head(25), "No POS sales available.")

    with st.expander("Shipments", expanded=False):
        _table_or_message(shipments.head(25), "No shipment records available.")

    with st.expander("Healed demand history", expanded=False):
        _table_or_message(healed.head(25), "No demand adjustments were created under this configuration.")

    with st.expander("Forecast comparison", expanded=False):
        _table_or_message(forecast_df.head(25), "No forecast impact found for the selected pair.")

    with st.expander("Trace table", expanded=False):
        _table_or_message(trace_df.head(25), "No forecast impact found for the selected pair.")


def main() -> None:
    _render_hero()

    st.sidebar.header("Demo Controls")
    confidence_threshold = st.sidebar.slider("Confidence threshold", 0.50, 0.99, 0.75, 0.01)
    lookback_days = st.sidebar.slider("Lookback days", 7, 28, 14, 1)
    fallback_stockout_days = st.sidebar.slider("Fallback stockout days", 1, 10, 3, 1)

    artifacts = cached_pipeline(
        confidence_threshold=confidence_threshold,
        lookback_days=lookback_days,
        fallback_stockout_days=fallback_stockout_days,
    )

    deductions = artifacts["classified_deductions"]
    adjustments = artifacts["demand_adjustments"]
    healed = artifacts["healed_sales"]
    forecast_df = artifacts["forecast_comparison"]
    trace_df = artifacts["trace_table"]
    summary = artifacts["summary"]
    pos_sales = artifacts["pos_sales"]
    shipments = artifacts["shipments"]

    _render_summary(summary)
    _render_metric_cards(summary)
    st.divider()
    _proof_section()
    st.divider()

    tab_intake, tab_healing, tab_forecast, tab_trace, tab_export = st.tabs(
        ["Deduction Intake", "Demand Healing", "Forecast Impact", "Finance-to-Supply-Chain Trace", "Data / Export"]
    )

    with tab_intake:
        _render_deduction_intake_tab(deductions)

    with tab_healing:
        _render_demand_healing_tab(adjustments, healed, pos_sales)

    with tab_forecast:
        _render_forecast_tab(forecast_df)

    with tab_trace:
        _render_trace_tab(trace_df)

    with tab_export:
        _render_export_tab(deductions, adjustments, healed, forecast_df, trace_df, pos_sales, shipments)

    st.divider()
    st.caption(
        "This is a local mock-data prototype for explaining the workflow. A production version would require real deduction evidence, ERP/retailer portal ingestion, planner approval, audit trails, and forecast model integration."
    )


if __name__ == "__main__":
    main()
