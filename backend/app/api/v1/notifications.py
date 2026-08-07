"""Notifications API routes."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user, get_project_service
from app.models.user import User
from app.services.project import ProjectService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
async def list_notifications(
    current_user: Annotated[User, Depends(get_current_user)],
    project_service: Annotated[ProjectService, Depends(get_project_service)],
) -> dict:
    """Return recent user activity as notifications."""
    from app.schemas.project import ProjectListResponse

    project_data = await project_service.list_projects(current_user.id, limit=10)
    items = []
    now = datetime.now(timezone.utc)

    for project in project_data.items:
        items.append({
            "id": f"proj-{project.id}",
            "type": "project",
            "title": f"Project ready: {project.title}",
            "body": f"Your project '{project.title}' is {project.status}.",
            "timestamp": project.created_at.isoformat() if project.created_at else now.isoformat(),
            "read": False,
            "icon": "project",
        })

    # Sort newest first
    items.sort(key=lambda x: x["timestamp"], reverse=True)

    return {"items": items, "total": len(items)}
