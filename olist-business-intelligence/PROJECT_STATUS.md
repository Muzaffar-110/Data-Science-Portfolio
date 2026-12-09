# Release status

- Source data: analyzed from all supplied analytical tables; raw files remain local and are not included.
- Aggregate generation: executed on the complete dataset and reconciled across monthly, category, seller and RFM segment summaries.
- Integrity: source row counts, order/item key grain, foreign-key coverage, status totals and the delivery/review sample were checked by `src/validate_outputs.mjs`.
- Offline visualization: generated from aggregate JSON; the four page sections and tab switching passed a local interaction check. A visual browser rendering check was not completed because browser inspection timed out.
- Native Power BI: the editable five-page report opened, refreshed and rendered in Desktop. See [screenshots, tested interactions and reproduction instructions](powerbi/native/README.md).
- SQL: DuckDB cross-checks are provided in `sql/validation.sql`; they were not executed because DuckDB was unavailable here.

Run `python sql/check_native.py data/raw` from the Olist project folder for the independent SQLite checks. All eight passed against the original Olist tables. They cover order and item grain, item-to-order coverage, merchandise GMV, active sellers, delivered AOV, dated deliveries, order-level reviews and observed repeat customers. Rebuilding the aggregate analysis from the extracted CSVs reproduced the existing analysis.json SHA-256 digest.
