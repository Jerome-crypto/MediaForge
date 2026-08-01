"""Integration tests for project endpoints."""
from __future__ import annotations

from httpx import AsyncClient


async def test_project_crud(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    create = await client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"title": "My Project", "description": "A test project"},
    )
    assert create.status_code == 201
    project = create.json()
    project_id = project["id"]
    assert project["title"] == "My Project"
    assert project["status"] == "active"

    get_one = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_one.status_code == 200
    assert get_one.json()["id"] == project_id

    listing = await client.get("/api/v1/projects", headers=auth_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    update = await client.patch(
        f"/api/v1/projects/{project_id}",
        headers=auth_headers,
        json={"title": "Updated Project"},
    )
    assert update.status_code == 200
    assert update.json()["title"] == "Updated Project"

    archive = await client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert archive.status_code == 200
    assert archive.json()["status"] == "archived"


async def test_project_not_found(client: AsyncClient, auth_headers: dict[str, str]) -> None:
    import uuid

    response = await client.get(f"/api/v1/projects/{uuid.uuid4()}", headers=auth_headers)
    assert response.status_code == 404


async def test_projects_require_auth(client: AsyncClient) -> None:
    response = await client.get("/api/v1/projects")
    assert response.status_code == 401
