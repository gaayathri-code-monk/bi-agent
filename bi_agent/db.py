import psycopg

from . import config

SCHEMA = """
CREATE TABLE customers (customer_id int PRIMARY KEY, city text NOT NULL);
CREATE TABLE products  (product_id int PRIMARY KEY, name text NOT NULL, category text NOT NULL,
                        unit_price numeric(10,2) NOT NULL);
CREATE TABLE sales     (order_id int PRIMARY KEY, order_date date NOT NULL,
                        customer_id int NOT NULL REFERENCES customers,
                        product_id int NOT NULL REFERENCES products,
                        quantity int NOT NULL CHECK (quantity > 0),
                        amount numeric(12,2) NOT NULL);
CREATE INDEX sales_date ON sales (order_date);
"""
TABLES = {"customers", "products", "sales"}


def rebuild(rows: list[dict]) -> None:
    """Drops and reloads everything in one transaction, then grants read-only access."""
    customers = {r["customer_id"]: r["city"] for r in rows}
    products = {}
    for r in rows:
        products.setdefault(r["product"], (len(products) + 1, r["category"], r["unit_price"]))

    with psycopg.connect(config.ADMIN_URL) as conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS sales, customers, products")
        cur.execute(SCHEMA)
        cur.executemany("INSERT INTO customers VALUES (%s, %s)", list(customers.items()))
        cur.executemany("INSERT INTO products VALUES (%s, %s, %s, %s)",
                        [(i, name, cat, price) for name, (i, cat, price) in products.items()])
        cur.executemany(
            "INSERT INTO sales VALUES (%s, %s, %s, %s, %s, %s)",
            [(r["order_id"], r["order_date"], r["customer_id"], products[r["product"]][0],
              r["quantity"], r["quantity"] * r["unit_price"]) for r in rows])
        # demo password; the role can only SELECT from these three tables
        cur.execute("""DO $$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bi_reader') THEN
                CREATE ROLE bi_reader LOGIN PASSWORD 'bi_reader';
            END IF; END $$""")
        cur.execute("GRANT USAGE ON SCHEMA public TO bi_reader")
        cur.execute("GRANT SELECT ON customers, products, sales TO bi_reader")


def run_readonly(sql: str) -> tuple[list[str], list[tuple]]:
    """Read-only user, read-only transaction, time limit, row limit."""
    with psycopg.connect(config.READER_URL) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute(f"SET LOCAL statement_timeout = {int(config.TIMEOUT_MS)}")
            cur.execute(sql)
            columns = [d.name for d in cur.description]
            return columns, cur.fetchmany(config.MAX_ROWS)


def schema_text() -> str:
    return SCHEMA.strip()
