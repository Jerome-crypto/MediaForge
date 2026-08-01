"""Generate subtitle files for story videos."""
from __future__ import annotations

from app.ai.video_studio.schemas import ScenePlan, SubtitlePlan
from app.models.video import SubtitleFormat


class SubtitleEngine:
    def generate(self, scenes: list[ScenePlan], *, language: str = "en") -> list[SubtitlePlan]:
        srt_content = self._build_srt(scenes)
        vtt_content = self._build_vtt(scenes)
        return [
            SubtitlePlan(
                format=SubtitleFormat.SRT.value,
                language=language,
                content=srt_content,
                storage_path="",
            ),
            SubtitlePlan(
                format=SubtitleFormat.VTT.value,
                language=language,
                content=vtt_content,
                storage_path="",
            ),
        ]

    @staticmethod
    def _format_timestamp(seconds: float, *, vtt: bool = False) -> str:
        millis = int((seconds - int(seconds)) * 1000)
        total_seconds = int(seconds)
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        separator = "." if vtt else ","
        return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{millis:03d}"

    def _build_srt(self, scenes: list[ScenePlan]) -> str:
        blocks: list[str] = []
        for index, scene in enumerate(scenes, start=1):
            start = scene.start_offset_seconds
            end = start + scene.duration_seconds
            text = scene.text_overlay.get("body") if scene.text_overlay else scene.description
            text = text or scene.title
            blocks.append(
                f"{index}\n{self._format_timestamp(start)} --> {self._format_timestamp(end)}\n{text}\n"
            )
        return "\n".join(blocks).strip() + "\n"

    def _build_vtt(self, scenes: list[ScenePlan]) -> str:
        lines = ["WEBVTT", ""]
        for scene in scenes:
            start = scene.start_offset_seconds
            end = start + scene.duration_seconds
            text = scene.text_overlay.get("body") if scene.text_overlay else scene.description
            text = text or scene.title
            lines.append(
                f"{self._format_timestamp(start, vtt=True)} --> {self._format_timestamp(end, vtt=True)}\n{text}\n"
            )
        return "\n".join(lines).strip() + "\n"
