# Data inventory and grain

Source period: **2016-09-04 through 2018-10-17**. Currency values are Brazilian reais (BRL). Original tables are CSV; no raw table is redistributed here.

| Source table | Rows | Grain | Key / join |
|---|---:|---|---|
| `olist_orders_dataset` | 99,441 | One row per order | `order_id` unique |
| `olist_customers_dataset` | 99,441 | One order-level customer/address record | `customer_id` unique; `customer_unique_id` identifies observed person across orders |
| `olist_order_items_dataset` | 112,650 | One order line | (`order_id`, `order_item_id`) unique |
| `olist_order_payments_dataset` | 103,886 | One payment installment/sequence | (`order_id`, `payment_sequential`) |
| `olist_order_reviews_dataset` | 99,224 | One review row | `review_id` repeats 814 times; retain row grain |
| `olist_products_dataset` | 32,951 | One product | `product_id` |
| `olist_sellers_dataset` | 3,095 | One seller | `seller_id` |
| `product_category_name_translation` | 71 | One category translation | `product_category_name` |
| `olist_geolocation_dataset` | 1,000,163 | One sampled postal-code coordinate | No unique key; excluded from this model |

Verified relationships: orders to customers by `customer_id`; items, payments and reviews to orders by `order_id`; items to products by `product_id`; items to sellers by `seller_id`; products to translation by category name. All 112,650 item lines matched an order, product and seller in the supplied tables; all payment order IDs matched orders. Geolocation has repeated postal prefixes and must be deduplicated/aggregated before it is used as a dimension.
