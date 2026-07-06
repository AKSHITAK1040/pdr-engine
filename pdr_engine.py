from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


RECONSTRUCTABLE_TYPES = {"shortage", "spoilage", "damaged_goods", "otif_failure"}
NON_OPERATIONAL_TYPES = {"trade_promotion", "pricing_mismatch"}
NON_OPERATIONAL_STATUSES = {"invalid", "disputed"}


def generate_mock_data(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Create a local-only CPG mock dataset for deductions, POS, and shipments."""
    rng = np.random.default_rng(seed)

    retailers = ["NorthMart", "FreshCo", "ValueMart"]
    skus = ["SKU-1001", "SKU-1002", "SKU-1003", "SKU-1004"]

    scenario_map: dict[tuple[str, str], dict[str, Any]] = {
        ("NorthMart", "SKU-1001"): {
            "event_date": pd.Timestamp("2026-06-05"),
            "baseline": 125,
            "stockout_days": 4,
            "recovery": 132,
        },
        ("FreshCo", "SKU-1002"): {
            "event_date": pd.Timestamp("2026-06-09"),
            "baseline": 72,
            "stockout_days": 2,
            "recovery": 76,
        },
        ("ValueMart", "SKU-1003"): {
            "event_date": pd.Timestamp("2026-06-12"),
            "baseline": 90,
            "stockout_days": 5,
            "recovery": 96,
        },
        ("NorthMart", "SKU-1004"): {
            "event_date": pd.Timestamp("2026-06-14"),
            "baseline": 58,
            "stockout_days": 3,
            "recovery": 60,
        },
    }

    deduction_rows = [
        {
            "deduction_id": "DED-001",
            "retailer": "NorthMart",
            "sku": "SKU-1001",
            "deduction_type": "shortage",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-05"),
            "shorted_units": 600,
            "deduction_amount": 4800.00,
            "evidence_type": "signed_shortage_claim",
            "confidence_score": 0.94,
        },
        {
            "deduction_id": "DED-002",
            "retailer": "FreshCo",
            "sku": "SKU-1002",
            "deduction_type": "spoilage",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-09"),
            "shorted_units": 180,
            "deduction_amount": 2100.00,
            "evidence_type": "warehouse_photo_set",
            "confidence_score": 0.91,
        },
        {
            "deduction_id": "DED-003",
            "retailer": "ValueMart",
            "sku": "SKU-1003",
            "deduction_type": "damaged_goods",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-12"),
            "shorted_units": 240,
            "deduction_amount": 1800.00,
            "evidence_type": "delivery_receipt_damage",
            "confidence_score": 0.88,
        },
        {
            "deduction_id": "DED-004",
            "retailer": "NorthMart",
            "sku": "SKU-1002",
            "deduction_type": "invalid_claim",
            "deduction_status": "disputed",
            "deduction_date": pd.Timestamp("2026-06-10"),
            "shorted_units": 90,
            "deduction_amount": 425.00,
            "evidence_type": "unverified_email_claim",
            "confidence_score": 0.62,
        },
        {
            "deduction_id": "DED-005",
            "retailer": "FreshCo",
            "sku": "SKU-1003",
            "deduction_type": "trade_promotion",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-11"),
            "shorted_units": 0,
            "deduction_amount": 1350.00,
            "evidence_type": "promo_agreement",
            "confidence_score": 0.96,
        },
        {
            "deduction_id": "DED-006",
            "retailer": "ValueMart",
            "sku": "SKU-1001",
            "deduction_type": "pricing_mismatch",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-13"),
            "shorted_units": 0,
            "deduction_amount": 275.00,
            "evidence_type": "invoice_price_variance",
            "confidence_score": 0.93,
        },
        {
            "deduction_id": "DED-007",
            "retailer": "FreshCo",
            "sku": "SKU-1004",
            "deduction_type": "shortage",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-15"),
            "shorted_units": 110,
            "deduction_amount": 760.00,
            "evidence_type": "partial_receipt_note",
            "confidence_score": 0.54,
        },
        {
            "deduction_id": "DED-008",
            "retailer": "NorthMart",
            "sku": "SKU-1004",
            "deduction_type": "otif_failure",
            "deduction_status": "valid",
            "deduction_date": pd.Timestamp("2026-06-14"),
            "shorted_units": 150,
            "deduction_amount": 1650.00,
            "evidence_type": "late_truck_pod",
            "confidence_score": 0.89,
        },
    ]

    deductions = pd.DataFrame(deduction_rows)

    start_date = pd.Timestamp("2026-05-28")
    dates = pd.date_range(start_date, periods=35, freq="D")

    base_velocity_by_pair = {
        ("NorthMart", "SKU-1001"): 125,
        ("FreshCo", "SKU-1002"): 72,
        ("ValueMart", "SKU-1003"): 90,
        ("NorthMart", "SKU-1004"): 58,
    }

    pos_rows: list[dict[str, Any]] = []
    for retailer in retailers:
        for sku in skus:
            scenario = scenario_map.get((retailer, sku), {})
            baseline = base_velocity_by_pair.get((retailer, sku), int(rng.integers(45, 110)))
            event_date = scenario.get("event_date")
            stockout_days = int(scenario.get("stockout_days", 0))
            recovery_velocity = int(scenario.get("recovery", baseline))

            for idx, current_date in enumerate(dates):
                if event_date is not None and event_date <= current_date < event_date + pd.Timedelta(days=stockout_days):
                    # Zero or near-zero sales here are censored by stockout, not true demand.
                    units = max(0, int(round(rng.normal(loc=baseline * 0.04, scale=1.0))))
                elif event_date is not None and current_date >= event_date + pd.Timedelta(days=stockout_days):
                    recovery_days = (current_date - (event_date + pd.Timedelta(days=stockout_days))).days
                    lift = 1.0 + min(recovery_days, 4) * 0.03
                    units = max(0, int(round(rng.normal(loc=recovery_velocity * lift, scale=max(2.0, baseline * 0.05)))))
                else:
                    seasonal_lift = 1.0 + 0.04 * np.sin(idx / 5.0 + len(retailer) * 0.2 + len(sku) * 0.15)
                    units = max(0, int(round(rng.normal(loc=baseline * seasonal_lift, scale=max(2.0, baseline * 0.06)))))

                pos_rows.append(
                    {
                        "date": current_date,
                        "retailer": retailer,
                        "sku": sku,
                        "units_sold": units,
                    }
                )

    pos_sales = pd.DataFrame(pos_rows)

    shipment_rows = [
        {
            "shipment_id": "SHP-001",
            "retailer": "NorthMart",
            "sku": "SKU-1001",
            "planned_delivery_date": pd.Timestamp("2026-06-05"),
            "actual_delivery_date": pd.Timestamp("2026-06-06"),
            "delivered_units": 300,
            "shorted_units": 600,
            "status": "partial_short",
        },
        {
            "shipment_id": "SHP-002",
            "retailer": "NorthMart",
            "sku": "SKU-1001",
            "planned_delivery_date": pd.Timestamp("2026-06-08"),
            "actual_delivery_date": pd.Timestamp("2026-06-09"),
            "delivered_units": 900,
            "shorted_units": 0,
            "status": "delivered",
        },
        {
            "shipment_id": "SHP-003",
            "retailer": "FreshCo",
            "sku": "SKU-1002",
            "planned_delivery_date": pd.Timestamp("2026-06-09"),
            "actual_delivery_date": pd.Timestamp("2026-06-10"),
            "delivered_units": 0,
            "shorted_units": 180,
            "status": "partial_short",
        },
        {
            "shipment_id": "SHP-004",
            "retailer": "FreshCo",
            "sku": "SKU-1002",
            "planned_delivery_date": pd.Timestamp("2026-06-11"),
            "actual_delivery_date": pd.Timestamp("2026-06-12"),
            "delivered_units": 760,
            "shorted_units": 0,
            "status": "delivered",
        },
        {
            "shipment_id": "SHP-005",
            "retailer": "ValueMart",
            "sku": "SKU-1003",
            "planned_delivery_date": pd.Timestamp("2026-06-12"),
            "actual_delivery_date": pd.Timestamp("2026-06-13"),
            "delivered_units": 200,
            "shorted_units": 240,
            "status": "partial_short",
        },
        {
            "shipment_id": "SHP-006",
            "retailer": "ValueMart",
            "sku": "SKU-1003",
            "planned_delivery_date": pd.Timestamp("2026-06-17"),
            "actual_delivery_date": pd.Timestamp("2026-06-17"),
            "delivered_units": 920,
            "shorted_units": 0,
            "status": "delivered",
        },
        {
            "shipment_id": "SHP-007",
            "retailer": "NorthMart",
            "sku": "SKU-1004",
            "planned_delivery_date": pd.Timestamp("2026-06-14"),
            "actual_delivery_date": pd.Timestamp("2026-06-15"),
            "delivered_units": 160,
            "shorted_units": 150,
            "status": "partial_short",
        },
        {
            "shipment_id": "SHP-008",
            "retailer": "NorthMart",
            "sku": "SKU-1004",
            "planned_delivery_date": pd.Timestamp("2026-06-17"),
            "actual_delivery_date": pd.Timestamp("2026-06-17"),
            "delivered_units": 610,
            "shorted_units": 0,
            "status": "delivered",
        },
    ]

    shipments = pd.DataFrame(shipment_rows)
    return deductions, pos_sales, shipments


def classify_deductions(deductions_df: pd.DataFrame, confidence_threshold: float = 0.75) -> pd.DataFrame:
    """Label each deduction so the demo can explain why it does or does not heal demand."""
    df = deductions_df.copy()

    decisions: list[str] = []
    reasons: list[str] = []
    for _, row in df.iterrows():
        deduction_type = str(row["deduction_type"])
        deduction_status = str(row["deduction_status"])
        confidence = float(row["confidence_score"])

        if deduction_status != "valid" or deduction_status in NON_OPERATIONAL_STATUSES:
            decisions.append("ignore_invalid_or_disputed")
            reasons.append("The claim is disputed or not marked valid, so it should not heal demand history.")
        elif deduction_type in NON_OPERATIONAL_TYPES:
            decisions.append("ignore_non_operational")
            reasons.append("This is a finance event, but not a stockout demand event.")
        elif confidence < confidence_threshold:
            decisions.append("manual_review_low_confidence")
            reasons.append("Operationally plausible, but the evidence confidence is below the current threshold.")
        elif deduction_type in RECONSTRUCTABLE_TYPES:
            decisions.append("reconstruct")
            reasons.append("Validated operational deduction can be translated into a stockout-aware planning signal.")
        else:
            decisions.append("ignore_non_operational")
            reasons.append("This deduction type should not trigger phantom demand reconstruction.")

    df["reconstruction_decision"] = decisions
    df["decision_reason"] = reasons
    return df


def filter_reconstructable_deductions(deductions_df: pd.DataFrame, confidence_threshold: float = 0.75) -> pd.DataFrame:
    """Keep only validated operational deductions that should trigger demand healing."""
    classified = classify_deductions(deductions_df, confidence_threshold=confidence_threshold)
    return classified.loc[classified["reconstruction_decision"] == "reconstruct"].copy()


def calculate_baseline_velocity(
    pos_sales_df: pd.DataFrame,
    retailer: str,
    sku: str,
    event_date: pd.Timestamp | str,
    lookback_days: int = 14,
) -> float:
    """Compute pre-shortage POS velocity before the deduction event."""
    event_ts = pd.Timestamp(event_date)
    start_ts = event_ts - pd.Timedelta(days=lookback_days)

    mask = (
        (pos_sales_df["retailer"] == retailer)
        & (pos_sales_df["sku"] == sku)
        & (pos_sales_df["date"] < event_ts)
        & (pos_sales_df["date"] >= start_ts)
    )
    window = pos_sales_df.loc[mask].sort_values("date")
    if window.empty:
        fallback = pos_sales_df.loc[
            (pos_sales_df["retailer"] == retailer)
            & (pos_sales_df["sku"] == sku)
            & (pos_sales_df["date"] < event_ts)
        ].sort_values("date")
        if fallback.empty:
            return 0.0
        return float(fallback["units_sold"].mean())

    return float(window["units_sold"].mean())


def estimate_stockout_duration(
    shipments_df: pd.DataFrame,
    retailer: str,
    sku: str,
    event_date: pd.Timestamp | str,
    fallback_stockout_days: int = 3,
) -> tuple[int, str]:
    """Estimate how long the stockout lasted using shipment recovery timing."""
    event_ts = pd.Timestamp(event_date)
    pair_shipments = shipments_df.loc[
        (shipments_df["retailer"] == retailer) & (shipments_df["sku"] == sku)
    ].copy()
    if pair_shipments.empty:
        return fallback_stockout_days, "fallback_default"

    pair_shipments["actual_delivery_date"] = pd.to_datetime(pair_shipments["actual_delivery_date"])
    pair_shipments["planned_delivery_date"] = pd.to_datetime(pair_shipments["planned_delivery_date"])

    failed_candidates = pair_shipments.loc[
        (pair_shipments["actual_delivery_date"] >= event_ts)
        & (pair_shipments["shorted_units"] > 0)
    ].sort_values("actual_delivery_date")

    if failed_candidates.empty:
        failed_candidates = pair_shipments.loc[
            (pair_shipments["planned_delivery_date"] >= event_ts)
            & (pair_shipments["shorted_units"] > 0)
        ].sort_values("actual_delivery_date")

    if failed_candidates.empty:
        return fallback_stockout_days, "fallback_default"

    failure_row = failed_candidates.iloc[0]
    failure_date = pd.Timestamp(failure_row["actual_delivery_date"])

    replenishment_candidates = pair_shipments.loc[
        (pair_shipments["actual_delivery_date"] > failure_date)
        & (pair_shipments["shorted_units"] == 0)
        & (pair_shipments["delivered_units"] > 0)
    ].sort_values("actual_delivery_date")

    if replenishment_candidates.empty:
        return fallback_stockout_days, "fallback_default"

    replenishment_date = pd.Timestamp(replenishment_candidates.iloc[0]["actual_delivery_date"])
    stockout_days = max(1, int((replenishment_date - failure_date).days))
    return stockout_days, f"shipment_gap_{failure_date.date()}_to_{replenishment_date.date()}"


def calculate_phantom_demand(baseline_velocity: float, stockout_days: int, shorted_units: int) -> int:
    """Cap phantom demand by the operational short so we do not invent demand beyond the failure."""
    estimated_lost_units = baseline_velocity * stockout_days
    phantom_demand = min(estimated_lost_units, shorted_units)
    return max(0, int(phantom_demand))


def _distribute_units(total_units: int, days: int) -> list[int]:
    if days <= 0:
        return [max(0, total_units)]

    base = total_units // days
    remainder = total_units % days
    return [base + (1 if idx < remainder else 0) for idx in range(days)]


def build_demand_adjustments(
    reconstructable_deductions: pd.DataFrame,
    pos_sales_df: pd.DataFrame,
    shipments_df: pd.DataFrame,
    lookback_days: int = 14,
    fallback_stockout_days: int = 3,
) -> pd.DataFrame:
    """Turn validated deductions into unconstrained demand adjustment records."""
    if reconstructable_deductions.empty:
        return pd.DataFrame(
            columns=[
                "adjustment_id",
                "deduction_id",
                "retailer",
                "sku",
                "deduction_type",
                "event_date",
                "stockout_start_date",
                "stockout_end_date",
                "baseline_velocity",
                "stockout_days",
                "stockout_source",
                "shorted_units",
                "phantom_demand_units",
                "reason",
                "confidence_score",
                "planning_action",
            ]
        )

    rows: list[dict[str, Any]] = []
    for idx, row in reconstructable_deductions.reset_index(drop=True).iterrows():
        retailer = str(row["retailer"])
        sku = str(row["sku"])
        event_date = pd.Timestamp(row["deduction_date"])

        baseline_velocity = calculate_baseline_velocity(
            pos_sales_df=pos_sales_df,
            retailer=retailer,
            sku=sku,
            event_date=event_date,
            lookback_days=lookback_days,
        )
        stockout_days, stockout_source = estimate_stockout_duration(
            shipments_df=shipments_df,
            retailer=retailer,
            sku=sku,
            event_date=event_date,
            fallback_stockout_days=fallback_stockout_days,
        )
        shorted_units = int(row["shorted_units"])
        phantom_demand_units = calculate_phantom_demand(
            baseline_velocity=baseline_velocity,
            stockout_days=stockout_days,
            shorted_units=shorted_units,
        )

        planning_action = "inject_unconstrained_demand_adjustment" if phantom_demand_units > 0 else "manual_review_required"
        reason = (
            "Validated operational deduction indicates demand was censored during a stockout window."
            if phantom_demand_units > 0
            else "The deduction is valid, but no defensible phantom demand could be calculated."
        )

        rows.append(
            {
                "adjustment_id": f"ADJ-{idx + 1:04d}",
                "deduction_id": row["deduction_id"],
                "retailer": retailer,
                "sku": sku,
                "deduction_type": row["deduction_type"],
                "event_date": event_date,
                "stockout_start_date": event_date,
                "stockout_end_date": event_date + pd.Timedelta(days=stockout_days),
                "baseline_velocity": round(float(baseline_velocity), 2),
                "stockout_days": int(stockout_days),
                "stockout_source": stockout_source,
                "shorted_units": shorted_units,
                "phantom_demand_units": int(phantom_demand_units),
                "reason": reason,
                "confidence_score": float(row["confidence_score"]),
                "planning_action": planning_action,
            }
        )

    return pd.DataFrame(rows)


def apply_demand_healing(pos_sales_df: pd.DataFrame, adjustments_df: pd.DataFrame) -> pd.DataFrame:
    """Heal censored POS demand by distributing phantom demand across the stockout window."""
    healed = pos_sales_df.copy().sort_values(["retailer", "sku", "date"]).reset_index(drop=True)
    healed["healed_units_sold"] = healed["units_sold"].astype(float)
    healed["is_healed"] = False
    healed["linked_deduction_id"] = ""

    if adjustments_df.empty:
        return healed

    for _, adj in adjustments_df.iterrows():
        phantom = int(adj["phantom_demand_units"])
        if phantom <= 0:
            continue

        start_date = pd.Timestamp(adj["stockout_start_date"])
        window_days = max(1, int(adj["stockout_days"]))
        allocation = _distribute_units(phantom, window_days)

        mask = (
            (healed["retailer"] == adj["retailer"])
            & (healed["sku"] == adj["sku"])
            & (healed["date"] >= start_date)
            & (healed["date"] < start_date + pd.Timedelta(days=window_days))
        )
        window_index = healed.loc[mask].sort_values("date").index.tolist()
        if not window_index:
            continue

        for idx, row_idx in enumerate(window_index):
            healed.at[row_idx, "healed_units_sold"] += allocation[idx]
            healed.at[row_idx, "is_healed"] = True
            healed.at[row_idx, "linked_deduction_id"] = str(adj["deduction_id"])

    healed["healed_units_sold"] = healed["healed_units_sold"].round(2)
    return healed


def forecast_next_period(
    demand_df: pd.DataFrame,
    retailer: str,
    sku: str,
    use_healed: bool = True,
    as_of_date: pd.Timestamp | str | None = None,
    forecast_window: int = 7,
) -> float:
    """Use a light weighted moving average for a simple, explainable forecast."""
    subset = demand_df.loc[(demand_df["retailer"] == retailer) & (demand_df["sku"] == sku)].copy()
    if subset.empty:
        return 0.0

    subset = subset.sort_values("date")
    if as_of_date is not None:
        cutoff = pd.Timestamp(as_of_date)
        subset = subset.loc[subset["date"] <= cutoff]
        if subset.empty:
            return 0.0

    series_column = "healed_units_sold" if use_healed and "healed_units_sold" in subset.columns else "units_sold"
    recent = subset[series_column].tail(forecast_window).astype(float).to_numpy()
    if len(recent) == 0:
        return 0.0

    weights = np.arange(1, len(recent) + 1, dtype=float)
    return float(np.average(recent, weights=weights))


def build_forecast_comparison(
    raw_sales_df: pd.DataFrame,
    healed_sales_df: pd.DataFrame,
    adjustments_df: pd.DataFrame,
    forecast_window: int = 7,
) -> pd.DataFrame:
    """Compare raw forecast versus healed forecast for each affected SKU-retailer pair."""
    if adjustments_df.empty:
        return pd.DataFrame(
            columns=[
                "retailer",
                "sku",
                "raw_forecast_units",
                "healed_forecast_units",
                "forecast_delta_units",
                "forecast_delta_percent",
                "production_plan_recommendation",
            ]
        )

    pairs = adjustments_df[["retailer", "sku"]].drop_duplicates().sort_values(["retailer", "sku"])
    rows: list[dict[str, Any]] = []
    for _, pair in pairs.iterrows():
        retailer = str(pair["retailer"])
        sku = str(pair["sku"])
        pair_adjustment = adjustments_df.loc[
            (adjustments_df["retailer"] == retailer) & (adjustments_df["sku"] == sku)
        ].sort_values("event_date").iloc[0]
        as_of_date = pair_adjustment["stockout_end_date"]
        raw_forecast = forecast_next_period(
            raw_sales_df,
            retailer,
            sku,
            use_healed=False,
            as_of_date=as_of_date,
            forecast_window=forecast_window,
        )
        healed_forecast = forecast_next_period(
            healed_sales_df,
            retailer,
            sku,
            use_healed=True,
            as_of_date=as_of_date,
            forecast_window=forecast_window,
        )
        delta_units = healed_forecast - raw_forecast
        delta_percent = (delta_units / raw_forecast * 100.0) if raw_forecast else 0.0

        if delta_units >= 15 or delta_percent >= 8:
            recommendation = "increase_next_cycle_plan"
        elif delta_units <= 5:
            recommendation = "no_material_change"
        else:
            recommendation = "manual_review"

        rows.append(
            {
                "retailer": retailer,
                "sku": sku,
                "raw_forecast_units": round(raw_forecast, 2),
                "healed_forecast_units": round(healed_forecast, 2),
                "forecast_delta_units": round(delta_units, 2),
                "forecast_delta_percent": round(delta_percent, 2),
                "production_plan_recommendation": recommendation,
            }
        )

    return pd.DataFrame(rows)


def build_trace_table(
    deductions_df: pd.DataFrame,
    adjustments_df: pd.DataFrame,
    forecast_df: pd.DataFrame,
) -> pd.DataFrame:
    """Build the finance-to-supply-chain trace from deduction evidence to planning action."""
    classified = deductions_df.copy()
    if "reconstruction_decision" not in classified.columns:
        classified = classify_deductions(classified)

    valid_operational = classified.loc[classified["reconstruction_decision"] == "reconstruct"].copy()
    if valid_operational.empty:
        return pd.DataFrame(
            columns=[
                "deduction_id",
                "deduction_type",
                "retailer",
                "sku",
                "evidence_type",
                "confidence_score",
                "phantom_demand_units",
                "raw_forecast_units",
                "healed_forecast_units",
                "forecast_delta_units",
                "production_plan_recommendation",
                "trace_status",
            ]
        )

    merged = valid_operational.merge(
        adjustments_df[
            [
                "deduction_id",
                "phantom_demand_units",
                "stockout_days",
                "baseline_velocity",
                "stockout_source",
            ]
        ],
        on="deduction_id",
        how="left",
    )
    merged = merged.merge(
        forecast_df[
            [
                "retailer",
                "sku",
                "raw_forecast_units",
                "healed_forecast_units",
                "forecast_delta_units",
                "production_plan_recommendation",
            ]
        ],
        on=["retailer", "sku"],
        how="left",
    )
    merged["trace_status"] = np.where(
        merged["phantom_demand_units"].notna() & merged["raw_forecast_units"].notna(),
        "linked",
        "missing_link",
    )
    return merged[
        [
            "deduction_id",
            "deduction_type",
            "retailer",
            "sku",
            "evidence_type",
            "confidence_score",
            "phantom_demand_units",
            "raw_forecast_units",
            "healed_forecast_units",
            "forecast_delta_units",
            "production_plan_recommendation",
            "trace_status",
        ]
    ].copy()


def build_business_summary(
    deductions_df: pd.DataFrame,
    adjustments_df: pd.DataFrame,
    forecast_df: pd.DataFrame,
    trace_df: pd.DataFrame,
) -> dict[str, Any]:
    """Summarize how much of the deduction stream actually changed the planning signal."""
    decision_counts = deductions_df["reconstruction_decision"].value_counts() if "reconstruction_decision" in deductions_df.columns else pd.Series(dtype=int)

    reconstructable_count = int(decision_counts.get("reconstruct", 0))
    ignored_count = int(
        decision_counts.get("ignore_non_operational", 0) + decision_counts.get("ignore_invalid_or_disputed", 0)
    )
    manual_review_count = int(decision_counts.get("manual_review_low_confidence", 0))
    total_phantom = int(adjustments_df["phantom_demand_units"].sum()) if not adjustments_df.empty else 0
    healed_skus = int(adjustments_df["sku"].nunique()) if not adjustments_df.empty else 0
    average_forecast_increase = float(forecast_df["forecast_delta_units"].mean()) if not forecast_df.empty else 0.0
    biggest_plan_correction = float(forecast_df["forecast_delta_units"].max()) if not forecast_df.empty else 0.0
    linked_amount = 0.0
    if not adjustments_df.empty:
        linked_amount = float(
            deductions_df.loc[
                deductions_df["deduction_id"].isin(adjustments_df["deduction_id"]),
                "deduction_amount",
            ].sum()
        )

    summary = {
        "total_deductions_analyzed": int(len(deductions_df)),
        "reconstructable_operational_deductions": reconstructable_count,
        "deductions_ignored_correctly": ignored_count,
        "low_confidence_deductions_sent_to_manual_review": manual_review_count,
        "total_phantom_demand_units_reconstructed": total_phantom,
        "skus_with_healed_demand": healed_skus,
        "average_forecast_increase_after_healing": round(average_forecast_increase, 2),
        "biggest_production_plan_correction": round(biggest_plan_correction, 2),
        "total_deduction_amount_linked_to_demand_healing": round(linked_amount, 2),
        "traced_deductions": int(len(trace_df)),
    }
    return summary


def run_pipeline(
    confidence_threshold: float = 0.75,
    lookback_days: int = 14,
    fallback_stockout_days: int = 3,
) -> dict[str, Any]:
    """Convenience wrapper for the terminal demo and Streamlit app."""
    deductions_df, pos_sales_df, shipments_df = generate_mock_data()
    classified_deductions = classify_deductions(deductions_df, confidence_threshold=confidence_threshold)
    reconstructable_deductions = classified_deductions.loc[
        classified_deductions["reconstruction_decision"] == "reconstruct"
    ].copy()

    adjustments_df = build_demand_adjustments(
        reconstructable_deductions=reconstructable_deductions,
        pos_sales_df=pos_sales_df,
        shipments_df=shipments_df,
        lookback_days=lookback_days,
        fallback_stockout_days=fallback_stockout_days,
    )
    healed_sales_df = apply_demand_healing(pos_sales_df, adjustments_df)
    forecast_df = build_forecast_comparison(pos_sales_df, healed_sales_df, adjustments_df)
    trace_df = build_trace_table(classified_deductions, adjustments_df, forecast_df)
    summary = build_business_summary(classified_deductions, adjustments_df, forecast_df, trace_df)

    return {
        "deductions": deductions_df,
        "classified_deductions": classified_deductions,
        "reconstructable_deductions": reconstructable_deductions,
        "pos_sales": pos_sales_df,
        "shipments": shipments_df,
        "demand_adjustments": adjustments_df,
        "healed_sales": healed_sales_df,
        "forecast_comparison": forecast_df,
        "trace_table": trace_df,
        "summary": summary,
    }
