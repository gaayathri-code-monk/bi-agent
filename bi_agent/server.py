"""MCP server: lets an AI assistant use the agent as tools. Run: python -m bi_agent.server"""
from mcp.server import MCPServer

from . import agent, db, guard

mcp = MCPServer("bi-agent")


@mcp.tool()
def get_schema() -> str:
    """Show the tables that can be queried."""
    return db.schema_text()


@mcp.tool()
def ask_question(question: str) -> str:
    """Answer a business question in plain English."""
    try:
        return str(agent.ask(question))
    except LookupError as e:
        return str(e)


@mcp.tool()
def run_sql(sql: str) -> str:
    """Run one read-only SELECT. Unsafe SQL is refused."""
    try:
        columns, rows = db.run_readonly(guard.check(sql))
    except guard.UnsafeQuery as e:
        return f"Refused: {e}"
    return str({"columns": columns, "rows": rows})


if __name__ == "__main__":
    mcp.run()
