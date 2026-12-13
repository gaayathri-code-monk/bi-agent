"""Turns a question into SQL."""
import json
import os
import re
import urllib.request

from . import config, db

SYSTEM = """You write PostgreSQL for a toy shop. Reply with ONE SELECT statement and nothing else.
Use only these tables:
{schema}
Revenue means SUM(sales.amount).
"Sold the most" means the highest SUM(sales.quantity), not the most money."""


def _prompt(question: str, error: str | None) -> str:
    return question if not error else f"{question}\nYour last query failed: {error}\nFix it."


def _only_sql(text: str) -> str:
    block = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return (block.group(1) if block else text).strip()


def claude_sql(question: str, error: str | None = None) -> str:
    """Claude API. Paid; needs ANTHROPIC_API_KEY."""
    import anthropic

    reply = anthropic.Anthropic().messages.create(
        model=config.CLAUDE_MODEL, max_tokens=1000,
        system=SYSTEM.format(schema=db.schema_text()),
        messages=[{"role": "user", "content": _prompt(question, error)}])
    return _only_sql("".join(b.text for b in reply.content if b.type == "text"))


def ollama_sql(question: str, error: str | None = None) -> str:
    """A model running on your own machine through Ollama. Free, no key."""
    body = {"model": config.OLLAMA_MODEL, "stream": False, "options": {"temperature": 0},
            "messages": [{"role": "system", "content": SYSTEM.format(schema=db.schema_text())},
                         {"role": "user", "content": _prompt(question, error)}]}
    request = urllib.request.Request(config.OLLAMA_URL + "/api/chat", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=180) as reply:
            return _only_sql(json.load(reply)["message"]["content"])
    except OSError as e:
        raise LookupError(f"Ollama call failed ({e}). Is Ollama running, and the model pulled?") from e


def ollama_running() -> bool:
    try:
        with urllib.request.urlopen(config.OLLAMA_URL + "/api/tags", timeout=2):
            return True
    except OSError:
        return False


# Offline mode: a few ready-made questions so the demo works with no API key. This is NOT AI.
DEMO = {
    "which product sold the most": "SELECT p.name, SUM(s.quantity) AS units FROM sales s "
        "JOIN products p USING (product_id) GROUP BY p.name ORDER BY units DESC LIMIT 1",
    "what is the total revenue": "SELECT SUM(amount) AS revenue FROM sales",
    "which city has the highest revenue": "SELECT c.city, SUM(s.amount) AS revenue FROM sales s "
        "JOIN customers c USING (customer_id) GROUP BY c.city ORDER BY revenue DESC LIMIT 1",
    "show revenue by month": "SELECT date_trunc('month', order_date) AS month, SUM(amount) AS revenue "
        "FROM sales GROUP BY 1 ORDER BY 1",
}


def demo_sql(question: str, error: str | None = None) -> str:
    key = question.lower().strip(" ?.")
    if key not in DEMO:
        raise LookupError("Offline mode only knows: " + "; ".join(DEMO))
    return DEMO[key]


def default_generator():
    """BI_LLM=claude | ollama | demo. If unset: Claude with a key, else Ollama, else demo."""
    choice = os.getenv("BI_LLM")
    if not choice:
        choice = "claude" if os.getenv("ANTHROPIC_API_KEY") else "ollama" if ollama_running() else "demo"
    return {"claude": claude_sql, "ollama": ollama_sql, "demo": demo_sql}[choice]
