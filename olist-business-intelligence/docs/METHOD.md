# Method and limitations

## Calculation sequence

1. Read the original UTF-8 gzip CSVs without third-party dependencies. Parse quoted fields and strip a UTF-8 BOM from headers.
2. Check table row counts, unique order and customer keys, item composite keys, review ID collisions, foreign-key coverage and order status totals.
3. Aggregate order-item merchandise price and freight separately to `order_id`; aggregate payment value to `order_id`; aggregate review score to an order-level mean. Never join raw items, payments and reviews directly: their different one-to-many grains would multiply measures.
4. Calculate delivery variance on delivered orders with both actual and estimated dates. “Late” means actual delivery after the estimate; early/on-time means less than or equal to the estimate.
5. Aggregate item price by translated category and seller. Count distinct orders separately from item lines.
6. Build customer RFM on `customer_unique_id`: recency from the latest source timestamp, frequency from distinct observed orders, monetary from the sum of item prices. Calculate sample quintile cut points; disclose ties.
7. Export aggregate monthly, category, seller and RFM-segment summaries plus `analysis.json`; embed that JSON in a local HTML dashboard.

## Independent SQL reconciliation

`sql/validation.sql` provides DuckDB queries to reproduce order-level item/payment totals, test key uniqueness and calculate delivery review summaries. It uses grouped subqueries before joining and reports measures at their intended grain. SQL is included as a portable cross-check recipe. The released calculation output was executed and verified by `src/analyze_olist.mjs`; no DuckDB runtime was available in this environment, so the SQL statements are not represented as executed here.

## Limitations

- The data is historical, covers Sep 2016–Oct 2018, and the last two observed months are extremely sparse. It cannot describe present-day performance.
- Delivery and review data are incomplete. Lateness uses the 96,470 delivered orders with an actual delivery timestamp; the paired review comparison uses 95,824 orders.
- The dataset contains item prices, freight and payment values, but not acquisition costs, commissions, refunds, seller fees, overhead, taxes or net revenue. GMV is not profit or margin.
- Delivery and reviews are observational. Their association may reflect product, geography, seller, customer or other factors; no causal model was fitted.
- Each source `customers` row is an order-address record. `customer_unique_id` is used for observed customer analysis; it is not a verified legal-person identity. RFM is sensitive to a short/censored observation window.
- Review `review_id` is not unique. The analysis preserves review rows and averages score per order for the delivery comparison. Multiple reviews can affect the order mean.
- RFM frequency is tied at one for its four quantile cut points. Quantile scoring does not create meaningful five-way frequency bands here.
- Category and seller figures are gross item-price sums, not quality scores. Sellers with large totals may simply have more orders or larger assortment.
- Power BI Desktop was not present for native report rendering, model validation or PBIX export. The offline dashboard is the verified visual deliverable; M/DAX/model guidance are supplied to reproduce a native report.
