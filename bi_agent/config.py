import os

ADMIN_URL = os.getenv("BI_ADMIN_URL", "postgresql://postgres:postgres@localhost:5432/bi")
READER_URL = os.getenv("BI_READER_URL", "postgresql://bi_reader:bi_reader@localhost:5432/bi")
CLAUDE_MODEL = os.getenv("BI_MODEL", "claude-haiku-5-5")
OLLAMA_MODEL = os.getenv("BI_MODEL", "qwen2.5-coder:3b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MAX_ROWS = 100
TIMEOUT_MS = 5000
