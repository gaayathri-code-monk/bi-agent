"""Question -> SQL -> safety check -> database. One retry if the SQL is wrong."""
import psycopg

from . import db, guard, llm


def ask(question: str, generate=None) -> dict:
    generate = generate or llm.default_generator()
    error = None
    for attempt in (1, 2):
        sql = generate(question, error)
        try:
            safe = guard.check(sql)
            columns, rows = db.run_readonly(safe)
            return {"question": question, "sql": safe, "columns": columns, "rows": rows}
        except (guard.UnsafeQuery, psycopg.errors.ProgrammingError, psycopg.errors.DataError,
                psycopg.errors.QueryCanceled) as e:
            error = str(e)
    return {"question": question, "error": error}
