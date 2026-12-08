# Olist Commercial & Operational Intelligence

An end-to-end, CPU-only business intelligence study of the **Brazilian E-Commerce Public Dataset by Olist**. This project rebuilds the analysis from the public CSV tables and supplies a four-view offline dashboard, reproducible aggregate outputs, SQL reconciliation queries, Power Query guidance and DAX measures.

> **Dashboard status:** `Dashboard.html` is an offline analytical dashboard generated from the verified aggregates. It is not a Power BI rendering. Power BI Desktop was unavailable in the build environment, so this release does not claim to include a validated PBIX or PBIP report. The folder `powerbi/` contains native Power Query and DAX source plus a model specification for rebuilding the semantic model in Power BI Desktop.

## Preview and results

Open the [offline dashboard](Dashboard.html) in any modern browser. It contains Executive, Operations, Customer and Commercial pages and has no external runtime dependencies.

- **99,441 orders** and **112,650 item lines** are present in the source files.
- Item-price merchandise GMV is **R$13.59 million** across all order statuses. Delivered-order merchandise GMV is **R$13.22 million**.
- Among the **96,470 delivered orders with an actual delivery date**, **7,826 (8.1%)** arrived after the estimated date.
- Mean review score was **4.29/5** for delivered orders that arrived on time or early and **2.57/5** for delivered orders arriving late. This is descriptive association, not evidence of causality.
- **2,997 of 96,096 observed customers** made more than one recorded order. The short observation window and identity resolution limit retention claims.
- `health_beauty` led categories by merchandise GMV at **R$1.26 million**. `watches_gifts` followed at **R$1.21 million**.

See [verified findings](docs/FINDINGS.md), [data model and grain](powerbi/MODEL.md), [method and limitations](docs/METHOD.md), and [study notes](docs/STUDY_GUIDE.md).

## Reproduce on Windows with 8 GB RAM

Requirements: Node.js 20+ (the analysis uses only Node built-ins), Power BI Desktop is optional. No cloud service, paid tool or npm package is required.

1. Download the original dataset from [Kaggle: Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Accept its **CC BY-NC-SA 4.0** terms and retain the attribution in [DATA_LICENSE.md](DATA_LICENSE.md).
2. Extract the CSV files into `data/raw/`. Keep this folder local; it is ignored by Git.
3. From this project folder, run:

   ```powershell
   node src/analyze_olist.mjs data/raw data/aggregate
   node src/build_dashboard.mjs
   node src/validate_outputs.mjs
   node src/test_dashboard.mjs
   ```

4. Open `Dashboard.html` locally. The generated aggregate tables are in `data/aggregate/`.
5. For SQL cross-checks, install DuckDB locally if desired and run the statements in `sql/validation.sql` after setting its `data/raw` paths. SQL is an independent reconciliation recipe; the published tested outputs were computed by the dependency-free Node analysis.

The public repository includes only aggregate outputs, never the source CSVs. Derived aggregates and findings retain the source dataset's noncommercial share-alike conditions. Review [DATA_LICENSE.md](DATA_LICENSE.md) before reuse.

## Files

| Path | Contents |
|---|---|
| `Dashboard.html` | Four-page offline dashboard |
| `src/analyze_olist.mjs` | CSV parsing, joins, integrity checks, metrics and aggregate exports |
| `src/build_dashboard.mjs` | Embeds current aggregate JSON in the offline dashboard |
| `src/validate_outputs.mjs` | Reconciles dataset grains, joins and aggregate totals |
| `src/test_dashboard.mjs` | Checks the four dashboard pages and tab navigation |
| `data/aggregate/` | Aggregate JSON/CSV only; no customer-level rows |
| `powerbi/PowerQuery.m` | Power Query import and safe pre-aggregation recipes |
| `powerbi/Measures.dax` | DAX measures for the described semantic model |
| `powerbi/MODEL.md` | Relationship diagram, grain, date roles and report page plan |
| `sql/validation.sql` | DuckDB queries to independently check totals and joins |
| `docs/` | Findings, methods, limitations, data grain and study notes |
| `DATA_LICENSE.md` | Source, attribution and redistribution conditions |

## Metric definitions

- **Merchandise GMV:** sum of `order_items.price`; freight is excluded and shown separately.
- **Payment value:** sum of `order_payments.payment_value`; it is a separately reported transaction measure, not substituted for merchandise GMV.
- **Late delivery:** delivered customer timestamp later than the estimated delivery timestamp. Eight delivered records have no actual customer-delivery date and are excluded from this denominator.
- **Order review:** average of all review rows for an order. Source `review_id` is not unique (814 repeated identifiers), so the source row is preserved as the review grain.
- **RFM:** customer-level descriptive features grouped by `customer_unique_id`; monetary is item price. Quantile ties occur, particularly for frequency, where all four cut points are one order.

## Scope and limitations

Historical marketplace data from Sep 2016 through Oct 2018; the final two months are sparse. There is no cost, commission, refund or margin dataset, so this project makes no profitability claim. The dataset is observational, has incomplete delivery/review coverage, and does not support causal claims about delivery and satisfaction. Read the detailed [limitations](docs/METHOD.md#limitations).
