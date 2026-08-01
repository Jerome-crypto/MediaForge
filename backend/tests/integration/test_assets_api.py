"""Integration tests for asset endpoints."""
from __future__ import annotations

from unittest.mock import patch

from httpx import AsyncClient


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_asset_upload_and_list(
    _mock_enqueue,
    client: AsyncClient,
    auth_headers: dict[str, str],
    mock_storage: object,
) -> None:
    project = await client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"title": "Asset Project"},
    )
    project_id = project.json()["id"]

    upload = await client.post(
        "/api/v1/assets/upload",
        headers=auth_headers,
        data={"project_id": project_id},
        files={"file": ("test.txt", b"hello world", "text/plain")},
    )
    assert upload.status_code == 201
    asset = upload.json()
    assert asset["file_type"] == "document"
    assert asset["download_url"] == "https://minio.test/signed"

    get_one = await client.get(f"/api/v1/assets/{asset['id']}", headers=auth_headers)
    assert get_one.status_code == 200

    listing = await client.get(
        f"/api/v1/assets/project/{project_id}",
        headers=auth_headers,
    )
    assert listing.status_code == 200
    assert listing.json()["total"] == 1


@patch("app.services.pipeline_runner.enqueue_content_intelligence_pipeline")
async def test_asset_upload_invalid_project(
    _mock_enqueue,
    client: AsyncClient,
    auth_headers: dict[str, str],
    mock_storage: object,
) -> None:
    import uuid

    response = await client.post(
        "/api/v1/assets/upload",
        headers=auth_headers,
        data={"project_id": str(uuid.uuid4())},
        files={"file": ("test.txt", b"data", "text/plain")},
    )
    assert response.status_code == 404
