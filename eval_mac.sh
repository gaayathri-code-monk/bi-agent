#!/bin/bash
# Runs only the AI evaluation and saves eval_log.txt. Run run_mac.sh once first.
cd "$(dirname "$0")" || exit 1
export BI_LLM=ollama BI_MODEL="${BI_MODEL:-qwen2.5-coder:3b}" BI_PG_PORT=5433
export BI_ADMIN_URL=postgresql://postgres:postgres@localhost:5433/bi
export BI_READER_URL=postgresql://bi_reader:bi_reader@localhost:5433/bi
source .venv/bin/activate
docker compose up -d --wait || docker compose up -d
python -m bi_agent evaluate 2>&1 | tee eval_log.txt
