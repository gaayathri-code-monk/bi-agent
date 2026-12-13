"""Runs test questions and compares the RESULTS with those of hand-written SQL."""
import json
from itertools import permutations
from decimal import Decimal
from pathlib import Path

from . import agent, db, llm

QUESTIONS = Path(__file__).resolve().parent.parent / "eval" / "questions.json"


def normalise(rows):
    """Ignore row order and tiny rounding differences."""
    return sorted(tuple(f"{v:.2f}" if isinstance(v, (Decimal, float)) else str(v) for v in row)
                  for row in rows)


def matches(got, expected) -> bool:
    """True if the expected columns appear in the answer. Extra columns are fine."""
    if len(got) != len(expected) or not got:
        return got == expected
    wanted = normalise(expected)
    return any(normalise([[row[i] for i in cols] for row in got]) == wanted
               for cols in permutations(range(len(got[0])), len(expected[0])))


def evaluate(generate=None) -> dict:
    generate = generate or llm.default_generator()
    results = []
    for case in json.loads(QUESTIONS.read_text()):
        _, expected = db.run_readonly(case["sql"])
        got = {}
        try:
            got = agent.ask(case["question"], generate)
            ok = "rows" in got and matches(got["rows"], expected)
        except LookupError:
            ok = False
        results.append({"question": case["question"], "correct": ok,
                        "sql": got.get("sql"), "got": got.get("rows", got.get("error")),
                        "expected": expected})
    return {"mode": generate.__name__, "correct": sum(r["correct"] for r in results),
            "total": len(results), "results": results}
