"""One flat CSV for Tableau."""
import csv
from pathlib import Path

import psycopg

from . import config

SQL = """SELECT s.order_id, s.order_date, c.city, p.name AS product, p.category, s.quantity, s.amount
FROM sales s JOIN customers c USING (customer_id) JOIN products p USING (product_id) ORDER BY 1"""


def export(path="out/sales_for_tableau.csv") -> int:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with psycopg.connect(config.READER_URL) as conn, conn.cursor() as cur:
        cur.execute(SQL)
        rows = cur.fetchall()
        with open(path, "w", newline="") as f:
            out = csv.writer(f)
            out.writerow([d.name for d in cur.description])
            out.writerows(rows)
    return len(rows)
