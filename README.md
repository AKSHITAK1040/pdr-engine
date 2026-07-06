# PDR Engine

Phantom-Demand Reconstructor

Independent mock-data proof of concept for turning validated CPG deductions into stockout-aware planning signals.

## Live Demo Link

TODO: add hosted Streamlit demo link here.

## Screenshot

TODO: add a screenshot in `screenshots/` and reference it here.

## Problem Statement

In CPG operations, a retailer deduction can look like a finance-only event. But when a valid shortage, spoilage, damaged-goods, or OTIF deduction is approved, it can also signal that POS demand was censored by a stockout.

If the planning system only sees zero sales during that window, it can misread a supply failure as true weak demand.

## Why Stockouts Poison Demand Forecasts

Zero POS sales during a stockout window do not necessarily mean the customer stopped buying. They often mean the shelf or DC ran out of inventory. When the model learns from censored demand, it can under-forecast the next cycle and create a second shortage.

## What Phantom Demand Means

Phantom demand is the estimated lost demand that was hidden by the supply issue. In this PoC, it is a confidence-based unconstrained demand adjustment, not automatic truth and not a promise of perfect forecasting.

## How PDR Engine Works

1. Detect valid operational deductions.
2. Identify the SKU, retailer, and event date.
3. Estimate pre-shortage POS velocity.
4. Estimate stockout duration from shipments.
5. Cap phantom demand by shorted units.
6. Heal POS demand history across the stockout window.
7. Compare raw forecast vs healed forecast.
8. Build a finance-to-supply-chain trace into a planning recommendation.

## Architecture Flow

```mermaid
flowchart LR
    A[Retailer deduction] --> B[Deduction validation]
    B --> C{Operational deduction valid?}

    C -- No --> D[Ignore for demand healing]
    C -- Low confidence --> E[Manual review]

    C -- Yes --> F[Find SKU / retailer / date]
    F --> G[Calculate pre-shortage POS velocity]
    G --> H[Estimate stockout duration]
    H --> I[Calculate phantom demand]

    I --> J[Create unconstrained demand adjustment]
    J --> K[Heal POS demand history]
    K --> L[Raw vs healed forecast comparison]
    L --> M[Production plan recommendation]

    M --> N[Finance-to-supply-chain trace]
```

## Streamlit Demo Sections

1. Deduction Intake
2. Demand Healing
3. Forecast Impact
4. Finance-to-Supply-Chain Trace
5. Data / Export

## Example Output

The terminal demo prints:

- deduction preview
- POS sales sample
- deduction classification table
- reconstructable deductions
- demand adjustment records
- healed demand history sample
- raw vs healed forecast comparison
- finance-to-supply-chain trace
- business summary

## How to Run Locally

```bash
python main.py
```

## How to Run the Streamlit Demo

```bash
streamlit run app.py
```

## How to Run with Docker

```bash
docker build -t phantom-demand-reconstructor .
docker run --rm phantom-demand-reconstructor
```

To run the Streamlit demo in Docker, override the command:

```bash
docker run --rm -p 8501:8501 phantom-demand-reconstructor streamlit run app.py --server.address 0.0.0.0
```

## Why This Matters for CPG Deduction-to-Production Workflows

When a valid shortage or spoilage deduction is approved, it is not only a finance event. It is also a supply-chain signal that demand may have been censored by a stockout. This PoC shows how a validated deduction can trigger an unconstrained demand adjustment, helping planners avoid under-forecasting the next cycle.

## Future Improvements

- real ERP / retailer portal ingestion
- real deduction evidence parsing
- Temporal workflow orchestration
- Snowflake / BigQuery integration
- probabilistic stockout duration estimation
- confidence scoring with historical dispute outcomes
- forecast model integration
- S&OP dashboard overlay
- SKU-location-level constraints
- human approval workflow
- audit trail linked to deduction evidence
- API endpoint for demand adjustment records

## Disclaimer

This is an independent mock-data prototype. It does not use external APIs, real retailer data, or guaranteed forecasting logic. It is a planning signal demo, not automatic truth.
