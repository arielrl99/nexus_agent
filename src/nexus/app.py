from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from nexus import store

app = FastAPI(title="Nexus Agent", version="0.1.0")


class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class DocumentInput(BaseModel):
    source: str = Field(min_length=1, max_length=500)
    text: str = Field(min_length=1)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/projects")
def projects() -> list[dict]:
    return store.list_projects()


@app.post("/projects", status_code=201)
def create_project(payload: ProjectInput) -> dict[str, str]:
    try:
        return store.create_project(payload.name)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/projects/{project_id}/documents", status_code=201)
def add_document(project_id: str, payload: DocumentInput) -> dict[str, int]:
    try:
        count = store.add_document(project_id, payload.source, payload.text)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"chunks_indexed": count}


@app.get("/search")
def search(
    q: Annotated[str, Query(min_length=1, max_length=1000)],
    project_id: str | None = None,
    limit: int = Query(default=6, ge=1, le=20),
) -> list[dict]:
    return store.search(q, project_id=project_id, limit=limit)
