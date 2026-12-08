# Verified findings

Computed from all eight analytical CSV tables in the Olist dataset. Monetary totals are in Brazilian reais (R$). Values are rounded for reporting; machine-readable aggregates preserve more precision.

## Executive

- The source contains **99,441 orders**, **112,650 item lines**, **96,478 delivered orders** and **96,096 observed unique customers**.
- Item-price merchandise GMV is **R$13,591,643.70** over all statuses and **R$13,221,498.11** for delivered orders. Freight totals **R$2,251,909.54**. Payment rows sum to **R$16,008,872.12**. These are separate accounting views with different row coverage; payment value should not be added to GMV.
- Delivered-order merchandise AOV is **R$137.04**. Average delivered order has **1.14 item lines**.
- Monthly merchandise GMV peaked in **November 2017 at R$1,010,271** across 7,544 orders. Sep 2018 has only 16 orders and Oct 2018 has 4, so endpoint months are incomplete and omitted from dashboard trend lines.

## Delivery and customer experience

- **7,826 of 96,470** delivered orders with actual delivery timestamps arrived after the estimate (**8.11%**). The mean actual-minus-estimated gap is **−11.18 days**; negative means delivery occurred earlier than the estimate.
- For orders with both delivery and review data, average review score was **4.294/5 (n=88,163)** for on-time/early orders and **2.567/5 (n=7,661)** for late orders, a **1.728-point descriptive gap**.
- A review score is associated with observed delivery timing in this sample. This is not a causal effect: the data does not control for product, geography, seller, customer expectations or other confounders.

## Customer and commercial

- **2,997 customers (3.12%)** made more than one recorded order; **93,099** appear once. This is observed purchase frequency, not a complete retention rate, because history is finite and starts/ends midstream.
- Customer RFM uses `customer_unique_id`, latest purchase in the dataset as the recency anchor, distinct observed order count as frequency and item prices as monetary. Frequency Q20/Q40/Q60/Q80 cut points all equal one. Ties make fine-grained frequency quintiles uninformative; use repeat vs one-order groups and interpret score bins cautiously.
- `health_beauty` led category merchandise GMV at **R$1,258,681** (8,836 orders); `watches_gifts` followed at **R$1,205,006** (5,624 orders). Category orders can overlap because an order can contain multiple categories.
- Highest-GMV individual seller in the supplied table has **R$229,473** from 1,132 orders. Seller IDs are pseudonymous; this is a sales ranking only, not a quality or profit ranking.

## Data quality findings

- `order_id` is unique across 99,441 orders. `customer_id` is unique across 99,441 order-address rows while `customer_unique_id` identifies 96,096 observed customers.
- `order_id + order_item_id` is unique across all 112,650 item rows. Items have zero orphan order, product or seller keys. Payments have zero orphan order keys.
- Review IDs repeat **814 times** relative to distinct IDs. Preserve the review table’s row grain; do not use `review_id` alone as a primary key.
- Status counts sum exactly to the 99,441 source orders; delivered rows total 96,478. Eight delivered orders lack an actual customer-delivery timestamp and are excluded from delivery-lateness calculations.

## Decision implications

Prioritize investigation of late-delivery pathways because late orders coincide with materially lower review scores. Start with a segmented operational review by seller state, category and month; treat it as diagnostic, not causal attribution. Monitor high-GMV categories and sellers using order count and freight alongside sales value. Avoid any margin or profitability decision until cost, refund, commission and seller-fee data are available.
