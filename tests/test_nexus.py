from fastapi.testclient import TestClient

from nexus.app import app
from nexus.store import add_document, create_project, list_projects, search


def test_create_project_and_rag_search(tmp_path):
    db = tmp_path / "nexus.sqlite3"
    project = create_project("Proyecto Demo", db)
    assert project == {"id": "proyecto-demo", "name": "Proyecto Demo"}

    count = add_document(
        project["id"],
        "decisiones.md",
        "La aplicación usará SQLite local para guardar decisiones del proyecto.",
        db,
    )
    assert count == 1
    results = search("SQLite decisiones", project_id=project["id"], db_path=db)
    assert results
    assert results[0]["source"] == "decisiones.md"
    assert "SQLite" in results[0]["body"]
    assert list_projects(db)[0]["chunks"] == 1


def test_replacing_document_removes_stale_search_results(tmp_path):
    db = tmp_path / "nexus.sqlite3"
    project = create_project("Demo", db)
    add_document(project["id"], "note.md", "El color antiguo es violeta.", db)
    add_document(project["id"], "note.md", "El color nuevo es verde.", db)
    assert not search("violeta", db_path=db)
    assert search("verde", db_path=db)


def test_api_health_create_and_ingest(tmp_path, monkeypatch):
    monkeypatch.setattr("nexus.store.DEFAULT_DB", tmp_path / "api.sqlite3")
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    project = client.post("/projects", json={"name": "API Demo"}).json()
    response = client.post(
        f"/projects/{project['id']}/documents",
        json={"source": "readme.md", "text": "Nexus comparte memoria persistente entre clientes."},
    )
    assert response.status_code == 201
    assert client.get("/search", params={"q": "memoria"}).json()
