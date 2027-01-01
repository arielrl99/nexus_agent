from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB = Path(os.environ.get("NEXUS_DB", "~/.nexus/nexus.sqlite3")).expanduser()
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 160


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or DEFAULT_DB).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    initialize(conn)
    return conn


@contextmanager
def connection(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
            source TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            project_id UNINDEXED, source UNINDEXED, body,
            tokenize = 'unicode61 remove_diacritics 2'
        );
        CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
            INSERT INTO chunks_fts(rowid, project_id, source, body)
            VALUES (new.id, new.project_id, new.source, new.body);
        END;
        CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
            DELETE FROM chunks_fts WHERE rowid = old.id;
        END;
        """
    )
    conn.commit()


def create_project(name: str, db_path: str | Path | None = None) -> dict[str, str]:
    clean_name = " ".join(name.strip().split())
    if not clean_name:
        raise ValueError("Project name cannot be empty")
    project_id = re.sub(r"[^a-z0-9]+", "-", clean_name.lower()).strip("-") or "project"
    with connection(db_path) as conn:
        existing = conn.execute("SELECT id, name FROM projects WHERE name = ?", (clean_name,)).fetchone()
        if existing:
            return dict(existing)
        base_id = project_id
        suffix = 2
        while conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone():
            project_id = f"{base_id}-{suffix}"
            suffix += 1
        conn.execute("INSERT INTO projects(id, name) VALUES (?, ?)", (project_id, clean_name))
        return {"id": project_id, "name": clean_name}


def list_projects(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        rows = conn.execute(
            "SELECT p.id, p.name, COUNT(c.id) AS chunks "
            "FROM projects p LEFT JOIN chunks c ON c.project_id = p.id "
            "GROUP BY p.id ORDER BY p.name COLLATE NOCASE"
        ).fetchall()
        return [dict(row) for row in rows]


def _split_text(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            boundary = text.rfind("\n", start + CHUNK_SIZE // 2, end)
            if boundary > start:
                end = boundary
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        if end == len(text):
            break
        start = max(start + 1, end - CHUNK_OVERLAP)
    return chunks


def add_document(
    project_id: str,
    source: str,
    text: str,
    db_path: str | Path | None = None,
) -> int:
    source = source.strip()
    if not source or not text.strip():
        raise ValueError("Both source and document text are required")
    chunks = _split_text(text)
    with connection(db_path) as conn:
        if not conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone():
            raise KeyError(f"Unknown project: {project_id}")
        conn.execute("DELETE FROM chunks WHERE project_id = ? AND source = ?", (project_id, source))
        conn.executemany(
            "INSERT INTO chunks(project_id, source, body) VALUES (?, ?, ?)",
            [(project_id, source, chunk) for chunk in chunks],
        )
    return len(chunks)


def search(
    query: str,
    project_id: str | None = None,
    limit: int = 6,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    # Build a safe FTS expression from plain words instead of accepting arbitrary FTS syntax.
    terms = re.findall(r"\w+", query, flags=re.UNICODE)
    if not terms:
        return []
    expression = " OR ".join(f'"{term.replace(chr(34), chr(34) * 2)}"*' for term in terms)
    limit = max(1, min(int(limit), 20))
    sql = (
        "SELECT c.project_id, p.name AS project_name, c.source, c.body, "
        "bm25(chunks_fts) AS rank FROM chunks_fts "
        "JOIN chunks c ON c.id = chunks_fts.rowid "
        "JOIN projects p ON p.id = c.project_id WHERE chunks_fts MATCH ?"
    )
    params: list[Any] = [expression]
    if project_id:
        sql += " AND c.project_id = ?"
        params.append(project_id)
    sql += " ORDER BY rank LIMIT ?"
    params.append(limit)
    with connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]
