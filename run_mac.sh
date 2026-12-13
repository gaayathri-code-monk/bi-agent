#!/bin/bash
# Runs the whole project on a Mac and saves everything to run_log.txt
cd "$(dirname "$0")" || exit 1
exec > >(tee run_log.txt) 2>&1
set -e
step() { echo; echo "== $* =="; }
stop() { echo "STOP: $*"; exit 1; }

export BI_LLM=ollama BI_MODEL="${BI_MODEL:-qwen2.5-coder:3b}" BI_PG_PORT=5433
export BI_ADMIN_URL=postgresql://postgres:postgres@localhost:5433/bi
export BI_READER_URL=postgresql://bi_reader:bi_reader@localhost:5433/bi

step "Checking tools"
PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v $c >/dev/null && $c -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then PY=$c; break; fi
done
[ -n "$PY" ] || stop "Need Python 3.11+: brew install python@3.12"
if ! java -version >/dev/null 2>&1; then
  export JAVA_HOME="$(brew --prefix openjdk@17 2>/dev/null)/libexec/openjdk.jdk/Contents/Home"
  export PATH="$JAVA_HOME/bin:$PATH"
fi
java -version 2>&1 | head -1 || stop "Need Java 17: brew install openjdk@17"
command -v docker >/dev/null || stop "Install Docker Desktop"
docker info >/dev/null 2>&1 || stop "Open Docker Desktop, wait for it to start, run again"
command -v ollama >/dev/null || stop "Install Ollama from ollama.com"
if ! curl -s localhost:11434/api/tags >/dev/null; then
  open -a Ollama || stop "Start Ollama, then run again"
  sleep 8
fi

step "Downloading the model $BI_MODEL (about 2 GB, first time only)"
ollama pull "$BI_MODEL"

step "Python packages"
$PY -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt

step "Docker Compose: PostgreSQL"
docker compose up -d
for i in $(seq 60); do
  docker compose exec -T postgres pg_isready -q -h 127.0.0.1 -U postgres -d bi && break
  sleep 1
done

step "Tests"
pytest -q

step "Load data"
python data/make_data.py
python -m bi_agent load

step "AI mode: one question"
python -m bi_agent ask "Which product sold the most?" || true

step "AI mode: evaluation"
python -m bi_agent evaluate

step "Tableau export"
python -m bi_agent export
ls /Applications | grep -i tableau || echo "Tableau is not installed"
echo; echo "DONE"
