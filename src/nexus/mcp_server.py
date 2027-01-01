"""MCP stdio server exposing the shared local project memory."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from nexus import store

mcp = FastMCP("Nexus Project Memory")


@mcp.tool()
def list_projects() -> str:
    """List projects stored in the local Nexus database."""
    return json.dumps(store.list_projects(), ensure_ascii=False)


@mcp.tool()
def search_memory(query: str, project_id: str | None = None, limit: int = 6) -> str:
    """Retrieve relevant saved project context for the current question."""
    results = store.search(query, project_id=project_id, limit=limit)
    return json.dumps(results, ensure_ascii=False)


@mcp.tool()
def save_memory(project_id: str, source: str, text: str) -> str:
    """Save or replace a named note/document in a Nexus project."""
    count = store.add_document(project_id, source, text)
    return f"Saved {count} searchable chunk(s) to {project_id}/{source}."


if __name__ == "__main__":
    mcp.run()
