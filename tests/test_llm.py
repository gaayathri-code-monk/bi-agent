import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from bi_agent import config, llm

SQL = "SELECT COUNT(*) FROM sales"


@pytest.fixture
def fake_server():
    """Stands in for Ollama and the Claude API: checks the plumbing, not the model."""
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            text = f"Here you go:\n```sql\n{SQL}\n```"
            if self.path.startswith("/api/chat"):
                reply = {"message": {"content": text}}
            else:
                reply = {"id": "msg_1", "type": "message", "role": "assistant", "model": "x",
                         "content": [{"type": "text", "text": text}], "stop_reason": "end_turn",
                         "usage": {"input_tokens": 1, "output_tokens": 1}}
            data = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", seen
    server.shutdown()


def test_ollama_request_and_reply(fake_server, monkeypatch):
    url, seen = fake_server
    monkeypatch.setattr(config, "OLLAMA_URL", url)
    assert llm.ollama_sql("how many orders?") == SQL
    assert "CREATE TABLE sales" in seen[0]["messages"][0]["content"]


def test_claude_request_and_reply(fake_server, monkeypatch):
    url, seen = fake_server
    monkeypatch.setenv("ANTHROPIC_BASE_URL", url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-key-for-test")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1,localhost")
    assert llm.claude_sql("how many orders?", "earlier error") == SQL
    assert "earlier error" in seen[0]["messages"][0]["content"]
