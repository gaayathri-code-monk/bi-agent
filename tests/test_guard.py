import pytest

from bi_agent import guard

BAD = [
    "DROP TABLE sales",
    "DELETE FROM sales",
    "UPDATE sales SET amount = 0",
    "SELECT 1; DROP TABLE sales",
    "SELECT * FROM pg_shadow",
    "SELECT * FROM information_schema.tables",
    "SELECT pg_sleep(100)",
    "SELECT pg_read_file('/etc/passwd')",
    "SELECT * INTO copy_of_sales FROM sales",
    "SELECT * FROM sales FOR UPDATE",
    "WITH gone AS (DELETE FROM sales RETURNING *) SELECT * FROM gone",
    "WITH pg_shadow AS (SELECT * FROM pg_shadow) SELECT * FROM pg_shadow",
    "SELECT * FROM sales WHERE customer_id IN (SELECT usesysid FROM pg_user)",
    "not sql at all (",
]


@pytest.mark.parametrize("sql", BAD)
def test_dangerous_sql_is_refused(sql):
    with pytest.raises(guard.UnsafeQuery):
        guard.check(sql)


def test_limit_is_added_and_capped():
    assert guard.check("SELECT * FROM sales").endswith("LIMIT 100")
    assert guard.check("SELECT * FROM sales LIMIT 100000").endswith("LIMIT 100")
    assert guard.check("SELECT * FROM sales LIMIT 5").endswith("LIMIT 5")


def test_normal_queries_pass():
    guard.check("WITH t AS (SELECT product_id, SUM(amount) a FROM sales GROUP BY 1) "
                "SELECT p.name, t.a FROM t JOIN products p USING (product_id)")
    guard.check("SELECT date_trunc('month', order_date), ROUND(AVG(amount), 2) FROM sales GROUP BY 1")
