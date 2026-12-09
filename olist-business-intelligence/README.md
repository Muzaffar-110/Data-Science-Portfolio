# Olist Commercial & Operational Intelligence

A reproducible business intelligence study of the **Brazilian E-Commerce Public Dataset by Olist**. The project analyzes 99,441 marketplace orders and presents the results in an editable five-page Power BI report.

> **Portfolio preview:** [Five Power BI Desktop screenshots](powerbi/native/screenshots/) · [Open the PBIP project](powerbi/native/README.md)

## Report pages

| Page | Focus | Screenshot |
| --- | --- | --- |
| Executive Overview | Merchandise value, demand and geography | [View](powerbi/native/screenshots/01-executive.jpg) |
| Operational Intelligence | Delivery timing, status and reviews | [View](powerbi/native/screenshots/02-operations.jpg) |
| Customer Intelligence | Observed repeat orders and RFM | [View](powerbi/native/screenshots/03-customer.jpg) |
| Commercial Performance | Category and seller performance | [View](powerbi/native/screenshots/04-commercial.jpg) |
| Insights & Strategic Recommendations | Questions for operational and commercial follow-up | [View](powerbi/native/screenshots/05-decisions.jpg) |

## Verified findings

- **99,441 orders** and **112,650 item lines** are present in the source files.
- Item-price merchandise GMV is **R$13.59 million** across all statuses. Delivered-order merchandise GMV is **R$13.22 million**.
- Among **96,470 delivered orders with an actual delivery date**, **7,826 (8.1%)** arrived after the estimated date.
- Mean review score was **4.29/5** for delivered orders that arrived on time or early and **2.57/5** for delivered orders arriving late. This is descriptive association, not evidence of causality.
- **2,997 of 96,096 observed customers** made more than one recorded order. The short observation window and identity resolution limit retention claims.
- health_beauty led categories by merchandise GMV at **R$1.26 million**; watches_gifts followed at **R$1.21 million**.

See [verified findings](docs/FINDINGS.md), [method and limitations](docs/METHOD.md), and the [source data inventory](docs/DATA_DICTIONARY.md).

## Reproduce the analysis and refresh Power BI

Requirements: Node.js 20+ for the dependency-free analysis. Power BI Desktop is required to open and refresh the native report. No cloud service or npm package is required.

1. Download the original dataset from [Kaggle: Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Accept its **CC BY-NC-SA 4.0** terms and retain the attribution in [DATA_LICENSE.md](DATA_LICENSE.md).
2. Extract the CSV files into `data/raw/`. Keep this folder local; it is ignored by Git.
3. From this project folder, regenerate and check the published aggregate outputs:

   ```powershell
   node src/analyze_olist.mjs data/raw data/aggregate
   node src/validate_outputs.mjs
   ```

4. For the native report, follow the [Power BI refresh instructions](powerbi/native/README.md). Set `DatasetPath` to the extracted source folder and refresh in Power BI Desktop.
5. For independent SQL verification, install DuckDB locally and run the statements in [sql/validation.sql](sql/validation.sql). The SQLite source-data checks can be run with `python sql/check_native.py data/raw`.

The public repository includes permitted aggregate outputs only; it does not include the original source CSVs. Derived aggregates and findings retain the source dataset's noncommercial share-alike conditions. Review [DATA_LICENSE.md](DATA_LICENSE.md) before reuse.

## Project files

| Path | Contents |
|---|---|
| `data/aggregate/` | Aggregate JSON/CSV outputs; no customer-level rows |
| `powerbi/native/` | Editable PBIP project, PBIR pages and visuals, TMDL semantic model, registered theme and five screenshots |
| `src/analyze_olist.mjs` | Source parsing, joins, integrity checks, metrics and aggregate exports |
| `src/validate_outputs.mjs` | Reconciles dataset grains, joins and aggregate totals |
| `sql/validation.sql` | DuckDB queries for independent metric and join checks |
| `sql/check_native.py` | SQLite checks against the original source tables |
| `docs/FINDINGS.md` | Verified business and data-quality findings |
| `docs/METHOD.md` | Calculation sequence and analytical limitations |
| `docs/DATA_DICTIONARY.md` | Source tables, row counts, grains and joins |
| `DATA_LICENSE.md` | Source, attribution and redistribution conditions |
| `LICENSE` | Project code license |

## Metric definitions

- **Merchandise GMV:** sum of `order_items.price`; freight is excluded and shown separately.
- **Payment value:** sum of `order_payments.payment_value`; it is a separately reported transaction measure, not substituted for merchandise GMV.
- **Late delivery:** delivered customer timestamp later than the estimated delivery timestamp. Eight delivered records have no actual customer-delivery date and are excluded from this denominator.
- **Order review:** average of all review rows for an order. Source `review_id` is not unique (814 repeated identifiers), so the source row is preserved as the review grain.
- **RFM:** customer-level descriptive features grouped by `customer_unique_id`; monetary is item price. Quantile ties occur, particularly for frequency, where all four cut points are one order.

## Scope and limitations

Historical marketplace data from Sep 2016 through Oct 2018; the final two months are sparse. There is no cost, commission, refund or margin dataset, so this project makes no profitability claim. The dataset is observational, has incomplete delivery/review coverage, and does not support causal claims about delivery and satisfaction. Read the detailed [limitations](docs/METHOD.md#limitations).
