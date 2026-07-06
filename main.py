from __future__ import annotations

import pandas as pd
from tabulate import tabulate

from pdr_engine import run_pipeline


def _prepare_for_display(df: pd.DataFrame) -> pd.DataFrame:
    display_df = df.copy()
    for column in display_df.columns:
        if pd.api.types.is_datetime64_any_dtype(display_df[column]):
            display_df[column] = display_df[column].dt.strftime("%Y-%m-%d")
    return display_df


def _print_table(title: str, df: pd.DataFrame, max_rows: int | None = None) -> None:
    print(f"\n{title}")
    print("-" * len(title))
    view = df.head(max_rows) if max_rows is not None else df
    if view.empty:
        print("(empty)")
        return
    print(tabulate(_prepare_for_display(view), headers="keys", tablefmt="github", showindex=False))


def _print_summary(summary: dict[str, object]) -> None:
    summary_df = pd.DataFrame(
        [{"metric": key, "value": value} for key, value in summary.items()]
    )
    print("\nFinal Business Summary")
    print("---------------------")
    print(tabulate(summary_df, headers="keys", tablefmt="github", showindex=False))


def main() -> None:
    artifacts = run_pipeline(confidence_threshold=0.75, lookback_days=14, fallback_stockout_days=3)

    print("Phantom-Demand Reconstructor")
    print("PDR Engine")
    print("A local demand-healing proof of concept for validated deduction signals.\n")

    _print_table("Deduction Data Preview", artifacts["deductions"], max_rows=8)
    _print_table("POS Sales Sample", artifacts["pos_sales"], max_rows=16)
    _print_table("Deduction Classification Table", artifacts["classified_deductions"], max_rows=20)
    _print_table("Reconstructable Deductions", artifacts["reconstructable_deductions"], max_rows=20)
    _print_table("Demand Adjustment Records", artifacts["demand_adjustments"], max_rows=20)
    healed_rows = artifacts["healed_sales"].loc[artifacts["healed_sales"]["is_healed"]].copy()
    _print_table("Healed Demand History Sample", healed_rows, max_rows=20)
    _print_table("Raw vs Healed Forecast Comparison", artifacts["forecast_comparison"], max_rows=20)
    _print_table("Finance-to-Supply-Chain Trace Table", artifacts["trace_table"], max_rows=20)
    _print_summary(artifacts["summary"])


if __name__ == "__main__":
    main()
