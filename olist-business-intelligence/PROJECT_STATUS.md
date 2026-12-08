# Release status

- Source data: analyzed from all supplied analytical tables; raw files remain local and are not included.
- Aggregate generation: executed on the complete dataset and reconciled across monthly, category, seller and RFM segment summaries.
- Integrity: source row counts, order/item key grain, foreign-key coverage, status totals and the delivery/review sample were checked by `src/validate_outputs.mjs`.
- Offline visualization: generated from aggregate JSON; the four page sections and tab switching passed a local interaction check. A visual browser rendering check was not completed because browser inspection timed out.
- Native Power BI: not rendered or validated in this environment because Power BI Desktop was unavailable. `powerbi/` is a model specification and source assets, not a PBIP/PBIX deliverable.
- SQL: DuckDB cross-checks are provided in `sql/validation.sql`; they were not executed because DuckDB was unavailable here.
