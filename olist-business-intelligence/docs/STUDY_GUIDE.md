# Study guide: Olist BI project

## 1. Why model grain comes first

An order can have multiple item lines, payment rows and review rows. A raw join of all three can duplicate every item value for each payment and review. The project aggregates payments and reviews by order before any order-level comparison, and keeps item analysis at `order_id + order_item_id` grain.

## 2. GMV, payments and profit

Merchandise GMV here is `SUM(order_items.price)`. Freight is a separate shipping charge. Payment value is `SUM(order_payments.payment_value)` across transactions/installments. These values are related but are not interchangeable; their difference can reflect statuses and payment composition. No costs are supplied, so profitability cannot be estimated.

## 3. Relationship design

Use a unique `DimOrder` row as a conformed bridge to line, payment and review facts. Keep filters single-direction from dimensions to facts. `DimCustomer` has one row per `customer_unique_id`; each order points to this durable observed-customer key. Product and seller dimensions filter item lines. Separate date roles or inactive relationships prevent purchase date, approval date and delivery date from being conflated.

## 4. RFM interpretation

Recency is days since the customer’s latest observed order, anchored to the dataset’s maximum purchase timestamp. Frequency is distinct orders per observed customer. Monetary is sum of line prices. High recency score means more recent; high frequency/monetary score means more. Calculate scores as descriptive ranks and inspect ties. Here 93,099 of 96,096 customers have one order, so frequency quintiles collapse at one.

## 5. Delivery vs review

Late is actual customer delivery after the promised estimate. The mean scores are 2.57 for late vs 4.29 for on-time/early orders. This is a strong association worth operational follow-up, but not proof that lateness caused the score difference. A causal claim would require a stronger design and adjustment for confounders.

## 6. Reproduce and audit

Download the licensed data locally, run the two Node commands in the README, and compare row counts and integrity checks with `data/aggregate/analysis.json`. Then run the DuckDB cross-check queries in `sql/validation.sql`. Preserve the raw files locally and check that no customer-level rows are copied to public outputs.

## Exam prompts

1. Why does joining raw item, payment and review rows inflate sales measures?
2. What exactly is the grain of an item, payment and review fact?
3. Why is merchandise GMV different from payment value and from profit?
4. Which denominator is used for late delivery, and why are eight delivered orders excluded?
5. What does `customer_unique_id` solve, and what identity uncertainty remains?
6. Why do frequency quintiles fail to create five meaningful groups?
7. What can and cannot be inferred from the delivery-review score difference?
8. Which fields/relationships are needed to compare seller and category metrics safely?
9. How would you represent order purchase date and actual delivery date in a Power BI model?
10. Which new cost and refund fields would be required to estimate margin?
