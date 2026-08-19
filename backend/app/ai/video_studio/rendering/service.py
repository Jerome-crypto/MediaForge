"""FFmpeg-based video rendering helpers."""
from __future__ import annotations

import subprocess
import uuid

from app.ai.video_studio.rendering.compositor import RenderOutput, VideoCompositor
from app.ai.video_studio.schemas import RenderPlan, ScenePlan
from app.core.logging import get_logger
from app.models.asset import Asset
from app.models.video import VideoAspectRatio, VideoRenderType, VideoResolution
from app.models.voice import Narration
from app.storage.minio import PREVIEWS_BUCKET, RENDERS_BUCKET, put_object, signed_url

log = get_logger("mediaforge.video.render")

RESOLUTION_MAP = {
    VideoResolution.HD_720P.value: {
        VideoAspectRatio.LANDSCAPE_16_9.value: (1280, 720),
        VideoAspectRatio.PORTRAIT_9_16.value: (720, 1280),
        VideoAspectRatio.SQUARE_1_1.value: (720, 720),
    },
    VideoResolution.FULL_HD_1080P.value: {
        VideoAspectRatio.LANDSCAPE_16_9.value: (1920, 1080),
        VideoAspectRatio.PORTRAIT_9_16.value: (1080, 1920),
        VideoAspectRatio.SQUARE_1_1.value: (1080, 1080),
    },
}


class VideoRenderService:
    """Render preview/final MP4 outputs and store them in MinIO."""

    def __init__(self, compositor: VideoCompositor | None = None) -> None:
        self._compositor = compositor or VideoCompositor()

    def render_project(
        self,
        *,
        project_id: uuid.UUID,
        video_project_id: uuid.UUID,
        scenes: list[ScenePlan],
        aspect_ratios: list[str],
        resolution: str,
        assets: list[Asset] | None = None,
        brand: dict | None = None,
        narration: Narration | None = None,
        include_preview: bool = True,
    ) -> list[RenderPlan]:
        total_duration = sum(scene.duration_seconds for scene in scenes) or 30.0
        renders: list[RenderPlan] = []
        for aspect_ratio in aspect_ratios:
            width, height = RESOLUTION_MAP[resolution][aspect_ratio]
            payload = self._render_video(
                scenes=scenes,
                width=width,
                height=height,
                assets=assets or [],
                brand=brand,
                narration=narration,
                total_duration=total_duration,
            )
            final_key = f"{project_id}/{video_project_id}/{aspect_ratio}_{resolution}_final.mp4"
            put_object(RENDERS_BUCKET, final_key, payload.data, content_type="video/mp4")
            renders.append(
                RenderPlan(
                    render_type=VideoRenderType.FINAL.value,
                    aspect_ratio=aspect_ratio,
                    resolution=resolution,
                    format="mp4",
                    storage_path=final_key,
                    duration_seconds=payload.duration_seconds,
                    file_size=len(payload.data),
                    content_type="video/mp4",
                    width=width,
                    height=height,
                    download_url=signed_url(RENDERS_BUCKET, final_key),
                )
            )
            if include_preview:
                preview_width = max(width // 4, 320)
                preview_height = max(height // 4, 180)
                preview_payload = self._render_video(
                    scenes=scenes,
                    width=preview_width,
                    height=preview_height,
                    assets=assets or [],
                    brand=brand,
                    narration=narration,
                    total_duration=total_duration,
                )
                preview_key = f"{project_id}/{video_project_id}/{aspect_ratio}_{resolution}_preview.mp4"
                put_object(PREVIEWS_BUCKET, preview_key, preview_payload.data, content_type="video/mp4")
                renders.append(
                    RenderPlan(
                        render_type=VideoRenderType.PREVIEW.value,
                        aspect_ratio=aspect_ratio,
                        resolution=resolution,
                        format="mp4",
                        storage_path=preview_key,
                        duration_seconds=preview_payload.duration_seconds,
                        file_size=len(preview_payload.data),
                        content_type="video/mp4",
                        width=preview_width,
                        height=preview_height,
                        download_url=signed_url(PREVIEWS_BUCKET, preview_key),
                    )
                )
        return renders

    def _render_video(
        self,
        *,
        scenes: list[ScenePlan],
        width: int,
        height: int,
        assets: list[Asset],
        brand: dict | None,
        narration: Narration | None,
        total_duration: float,
    ) -> RenderOutput:
        try:
            return self._compositor.render(
                scenes=scenes,
                width=width,
                height=height,
                assets=assets,
                brand=brand,
                narration=narration,
            )
        except Exception as exc:
            log.warning("video.render_compositor_fallback", error=str(exc))
            return self._render_placeholder(total_duration, width, height)

    def store_subtitle(self, *, project_id: uuid.UUID, video_project_id: uuid.UUID, fmt: str, content: str) -> str:
        from app.storage.minio import SUBTITLES_BUCKET

        key = f"{project_id}/{video_project_id}/captions.{fmt}"
        content_type = "text/vtt" if fmt == "vtt" else "application/x-subrip"
        put_object(SUBTITLES_BUCKET, key, content.encode("utf-8"), content_type=content_type)
        return key

    @staticmethod
    def _render_placeholder(duration: float, width: int, height: int) -> RenderOutput:
        dur = max(float(duration or 5.0), 2.0)
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x0F172A:s={width}x{height}:d={dur}",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            "pipe:1",
        ]
        try:
            result = subprocess.run(cmd, check=True, capture_output=True)
            return RenderOutput(data=result.stdout, duration_seconds=dur)
        except (FileNotFoundError, subprocess.CalledProcessError) as exc:
            log.warning("video.ffmpeg_placeholder_fallback", error=str(exc))
            placeholder = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
            return RenderOutput(data=placeholder, duration_seconds=dur)
