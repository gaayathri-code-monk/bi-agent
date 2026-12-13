"""Checks AI-written SQL before it goes anywhere near the database."""
import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import traverse_scope

from . import config
from .db import TABLES

FORBIDDEN = (exp.Insert, exp.Update, exp.Delete, exp.Merge, exp.Create, exp.Drop, exp.Alter,
             exp.Command, exp.Into, exp.Lock, exp.TruncateTable)


class UnsafeQuery(ValueError):
    pass


def check(sql: str) -> str:
    """Returns a cleaned, row-limited query, or raises UnsafeQuery."""
    try:
        statements = [s for s in sqlglot.parse(sql, read="postgres") if s is not None]
        if len(statements) != 1:
            raise UnsafeQuery("Exactly one statement is allowed")
        tree = statements[0]
        if not isinstance(tree, (exp.Select, exp.SetOperation)):
            raise UnsafeQuery("Only SELECT is allowed")
        if any(isinstance(node, FORBIDDEN) for node in tree.walk()):
            raise UnsafeQuery("Query tries to change or lock data")
        # Unknown functions (pg_sleep, pg_read_file, dblink ...) are refused.
        for fn in tree.find_all(exp.Anonymous):
            raise UnsafeQuery(f"Function not allowed: {fn.name}")
        for scope in traverse_scope(tree):
            for source in scope.sources.values():
                if isinstance(source, exp.Table):
                    if source.name.lower() not in TABLES or source.db not in ("", "public"):
                        raise UnsafeQuery(f"Table not allowed: {source.sql()}")
    except SqlglotError as e:
        raise UnsafeQuery(f"Could not understand the SQL: {e}") from e

    limit = tree.args.get("limit")
    value = limit.expression if limit else None
    if not (isinstance(value, exp.Literal) and value.is_int and int(value.this) <= config.MAX_ROWS):
        tree = tree.limit(config.MAX_ROWS)
    return tree.sql(dialect="postgres")
