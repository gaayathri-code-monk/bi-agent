# AI-Powered Business Intelligence Agent

Ask a toy shop's sales data a question in plain English.
Raw CSV -> PySpark cleaning -> PostgreSQL -> question -> SQL (AI) -> safety check -> answer.
The data is made up by data/make_data.py.

## Needs

Python 3.11+, Java 17 or 21 (for PySpark), Docker or a local PostgreSQL.

## Run

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    docker compose up -d               # starts PostgreSQL
    python data/make_data.py
    python -m bi_agent load
    python -m bi_agent ask "Which product sold the most?"
    python -m bi_agent evaluate
    python -m bi_agent export          # CSV for Tableau
    pytest                             # reloads the database with test data

## One command on a Mac

    bash run_mac.sh

Runs everything with a local model through Ollama, and saves run_log.txt. PostgreSQL uses port 5433.

## AI mode

Set BI_LLM to choose who writes the SQL:

- `ollama`: a local model, free, no key (default model qwen2.5-coder:3b).
- `claude`: paid API, needs ANTHROPIC_API_KEY. Never put the key in the code.
- `demo`: four ready-made questions only. This is not AI.

## MCP

`python -m bi_agent.server` starts the server (stdio) with get_schema, ask_question and run_sql.

## Tableau

Open out/sales_for_tableau.csv in Tableau Public: Connect > Text file.
Suggested charts: revenue by month (line), revenue by city (bar), units by product (bar).

## Safety layers

1. Parser check: one SELECT only, three allowed tables, unknown functions refused.
2. Row limit (100) and time limit (5 s).
3. Database user that can only SELECT from those tables, in a read-only transaction.

## Known limits

- Valid SQL can still answer the wrong question. The SQL is shown so a person can check it.
- PySpark output is collected into memory before loading: fine for this size, not for huge files.
- Demo passwords are for your own machine only.
