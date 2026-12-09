"""Cross-check report baselines directly from the original CSVs with SQLite."""
import csv
import gzip
import sqlite3
import sys
from pathlib import Path

root = Path(sys.argv[1])
db = sqlite3.connect(":memory:")
schema = {
    "orders": ("orders", "order_id customer_id order_status order_delivered_customer_date order_estimated_delivery_date"),
    "items": ("order_items", "order_id order_item_id seller_id price freight_value"),
    "reviews": ("order_reviews", "order_id review_score"),
    "customers": ("customers", "customer_id customer_unique_id"),
}
for table, (source, fields) in schema.items():
    columns = fields.split()
    path = root / f"olist_{source}_dataset.csv"
    if path.exists():
        handle = path.open(encoding="utf-8-sig", newline="")
    else:
        handle = gzip.open(str(path) + ".gz", "rt", encoding="utf-8-sig", newline="")
    db.execute(f"CREATE TABLE {table} ({', '.join(columns)})")
    with handle:
        rows = ([row[c] or None for c in columns] for row in csv.DictReader(handle))
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for c in columns)})", rows)

def check(label, query, expected):
    actual = db.execute(query).fetchone()
    if actual != expected:
        raise ValueError(f"{label}: expected {expected}, got {actual}")
    print(label, actual)

check("Order grain", "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM orders", (99441, 99441))
check("Item grain", "SELECT COUNT(*), COUNT(DISTINCT order_id || ':' || order_item_id) FROM items", (112650, 112650))
check("Item to order coverage", "SELECT COUNT(*) FROM items LEFT JOIN orders USING(order_id) WHERE orders.order_id IS NULL", (0,))
check("Merchandise GMV and active sellers", "SELECT ROUND(SUM(price),2), COUNT(DISTINCT seller_id) FROM items", (13591643.70, 3095))
check("Delivered AOV", """
    WITH merchandise AS (SELECT order_id, SUM(price) AS value FROM items GROUP BY order_id)
    SELECT ROUND(SUM(value)/COUNT(*),2) FROM orders LEFT JOIN merchandise USING(order_id)
    WHERE order_status='delivered'""", (137.04,))
check("Late deliveries and denominator", """
    SELECT SUM(order_delivered_customer_date > order_estimated_delivery_date), COUNT(*) FROM orders
    WHERE order_status='delivered' AND order_delivered_customer_date IS NOT NULL
      AND order_estimated_delivery_date IS NOT NULL""", (7826, 96470))
check("Late and on-time mean order review", """
    WITH scores AS (SELECT order_id, AVG(review_score) AS score FROM reviews GROUP BY order_id)
    SELECT ROUND(AVG(CASE WHEN order_delivered_customer_date > order_estimated_delivery_date THEN score END),2),
           ROUND(AVG(CASE WHEN order_delivered_customer_date <= order_estimated_delivery_date THEN score END),2)
    FROM orders JOIN scores USING(order_id) WHERE order_status='delivered'""", (2.57,4.29))
check("Observed and repeat customers", """
    WITH counts AS (SELECT customer_unique_id, COUNT(*) AS frequency FROM orders JOIN customers USING(customer_id)
                    GROUP BY customer_unique_id)
    SELECT COUNT(*), SUM(frequency>1) FROM counts""", (96096,2997))
