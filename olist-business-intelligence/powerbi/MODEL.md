# Power BI semantic model and report plan

The source environment did not include Power BI Desktop, so no native report file is claimed. These model definitions, Power Query, DAX and page specifications are reproducible authoring assets; use them to build a PBIP/PBIX on a machine with Power BI Desktop and validate there.

## Table grains

| Table | Grain | Notes |
|---|---|---|
| `DimOrder` | One row per `order_id` | Contains dates, status, `customer_unique_id`, `order_purchase_date` and `delivery_variance_days = actual delivery - estimate` |
| `DimCustomer` | One row per `customer_unique_id` | Customer identity is observed/anonymized, not a verified legal identity |
| `FactOrderItems` | One row per (`order_id`, `order_item_id`) | Merchandise price, freight, product and seller keys |
| `FactPayments` | One source row per (`order_id`, `payment_sequential`) | Never join raw payments directly to raw items |
| `FactReviews` | One source review row | `review_id` repeats; do not use it as unique key |
| `DimProduct` | One row per `product_id` | Includes translated category; category may be unknown |
| `DimSeller` | One row per `seller_id` | State/city descriptive fields |
| `DimDate` | One row per calendar date | Create calendar covering all order dates; use role-playing dates or inactive relationships |

## Relationships

```mermaid
erDiagram
  DimCustomer ||--o{ DimOrder : customer_unique_id
  DimOrder ||--o{ FactOrderItems : order_id
  DimOrder ||--o{ FactPayments : order_id
  DimOrder ||--o{ FactReviews : order_id
  DimProduct ||--o{ FactOrderItems : product_id
  DimSeller ||--o{ FactOrderItems : seller_id
  DimDate ||--o{ DimOrder : order_purchase_date
```

Set one-to-many cardinality and single-direction filtering from dimensions into facts. `DimCustomer` filters `DimOrder`, which filters each fact. Do not create relationships between item, payment and review facts. Use `DimOrder` as the common order bridge. For approval, carrier handoff, actual delivery and estimate dates, either create separate role-playing date dimensions or use inactive date relationships with explicit measures.

`DimOrder[delivery_variance_days]` is actual customer-delivery date minus estimated date; positive is late, zero/negative is on-time/early. Keep blank where either date is missing.

## Power Query steps

`PowerQuery.m` imports the local CSVs, applies types, joins the order-level customer key, translates product categories and creates order-level payment/review aggregates. Keep raw `FactPayments` and `FactReviews` only if transaction/review detail is required. Use order aggregates for order-grain comparisons. Avoid a wide denormalized fact combining items, payments and reviews.

Paste `PowerQuery.m` into a blank query named `OlistSource` after changing `DataFolder` to the local absolute path. It returns a record of prepared tables. Create one referenced query per table with expressions such as `= OlistSource[DimOrder]`, `= OlistSource[FactOrderItems]` and `= OlistSource[DimProduct]`; load the required tables and create the relationships above. Create a calendar table in DAX or Power Query and relate its date to `DimOrder[order_purchase_date]`.

## Four report pages

1. **Executive:** order count, delivered GMV/AOV, payment value separately, monthly item GMV and delivery/review highlights.
2. **Operations:** status funnel, late rate, delivery variance distribution and review score by delivery outcome.
3. **Customer:** observed unique customers, repeat-order share, RFM score distributions and order frequency; explain censoring and ties.
4. **Commercial:** category and seller item GMV, item lines, distinct orders and freight; state that no margin data exists.

## Measure scope

See `Measures.dax`. For order-level measures, count distinct `DimOrder[order_id]`. Item measures sum only `FactOrderItems`. Payment measures sum only `FactPayments`. Review scores average review rows; optionally use `FactReviewsByOrder` for equal-weight-per-order analysis. Sales, payment and freight are presented as separate metrics.
