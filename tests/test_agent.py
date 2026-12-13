import asyncio

import psycopg
import pytest
from mcp import Client

from bi_agent import agent, db, evaluate, export, llm
from bi_agent.server import mcp


def test_dirty_rows_are_rejected(loaded):
    assert loaded == {"read": 2005, "loaded": 2000, "rejected": 5}


def test_question_gets_an_answer(loaded):
    result = agent.ask("What is the total revenue?", llm.demo_sql)
    _, expected = db.run_readonly("SELECT SUM(amount) FROM sales")
    assert result["rows"] == expected


def test_one_retry_fixes_a_wrong_column(loaded):
    def generate(question, error=None):
        return "SELECT SUM(amount) FROM sales" if error else "SELECT SUM(price) FROM sales"

    assert "rows" in agent.ask("revenue", generate)


def test_database_itself_refuses_writes(loaded):   # even if the guard were skipped
    with pytest.raises((psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction)):
        db.run_readonly("DELETE FROM sales")


def test_evaluation_compares_results(loaded):
    report = evaluate.evaluate(llm.demo_sql)
    assert (report["correct"], report["total"]) == (4, 12)  # offline mode knows only 4


def test_checker_allows_extra_columns_but_not_wrong_values():
    assert evaluate.matches([("Hyderabad", 5)], [("Hyderabad",)])
    assert evaluate.matches([(2025, 1, 10), (2025, 2, 20)], [(20,), (10,)])
    assert not evaluate.matches([("Drone", 9)], [("Robot",)])


def test_tableau_export(loaded, tmp_path):
    assert export.export(tmp_path / "t.csv") == 2000


def test_mcp_tools(loaded):
    async def run():
        async with Client(mcp) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            ok = await client.call_tool("run_sql", {"sql": "SELECT COUNT(*) FROM sales"})
            no = await client.call_tool("run_sql", {"sql": "DROP TABLE sales"})
            return names, ok.content[0].text, no.content[0].text

    names, ok, no = asyncio.run(run())
    assert names == {"get_schema", "ask_question", "run_sql"}
    assert "2000" in ok
    assert no.startswith("Refused")
