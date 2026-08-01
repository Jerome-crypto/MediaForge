"""Unit tests for video render service."""
from __future__ import annotations

import uuid
from unittest.mock import MagicMock, patch

from app.ai.video_studio.rendering.compositor import RenderOutput
from app.ai.video_studio.rendering.service import VideoRenderService


@patch("app.ai.video_studio.rendering.service.put_object")
@patch("app.ai.video_studio.rendering.service.signed_url", return_value="https://minio.test/render")
def test_render_service_uses_compositor(_mock_url, _mock_put):
    compositor = MagicMock()
    compositor.render.return_value = RenderOutput(data=b"mp4-bytes", duration_seconds=12.0)
    service = VideoRenderService(compositor=compositor)

    renders = service.render_project(
        project_id=uuid.uuid4(),
        video_project_id=uuid.uuid4(),
        scenes=[],
        aspect_ratios=["16_9"],
        resolution="1080p",
        include_preview=False,
    )
    compositor.render.assert_called_once()
    assert len(renders) == 1
    assert renders[0].duration_seconds == 12.0
    _mock_put.assert_called_once()


@patch("app.ai.video_studio.rendering.service.put_object")
@patch("app.ai.video_studio.rendering.service.signed_url", return_value="https://minio.test/render")
def test_render_service_stores_subtitle(_mock_url, _mock_put):
    key = VideoRenderService().store_subtitle(
        project_id=uuid.uuid4(),
        video_project_id=uuid.uuid4(),
        fmt="srt",
        content="1\n00:00:00,000 --> 00:00:05,000\nIntro\n",
    )
    assert key.endswith(".srt")
    _mock_put.assert_called_once()
