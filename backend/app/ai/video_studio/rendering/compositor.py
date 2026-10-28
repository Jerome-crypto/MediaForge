"""FFmpeg compositor: Ken Burns, clip scaling, brand overlays, audio mix."""
from __future__ import annotations

import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.ai.video_studio.schemas import ScenePlan
from app.core.logging import get_logger
from app.models.asset import Asset, AssetType
from app.models.video import SceneType
from app.models.voice import Narration
from app.storage.minio import MUSIC_BUCKET, NARRATIONS_BUCKET, UPLOADS_BUCKET, get_object

log = get_logger("mediaforge.video.compositor")

FPS = 30
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


@dataclass(slots=True)
class RenderOutput:
    data: bytes
    duration_seconds: float


def escape_drawtext(text: str) -> str:
    """Escape text for FFmpeg drawtext filter."""
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


_FONT_CANDIDATES: list[Path] = [
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("C:/Windows/Fonts/calibrib.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("C:/Windows/Fonts/segoeui.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
]


def _find_font() -> str:
    """Return absolute path to best available bold font, escaped for FFmpeg, or empty string."""
    for p in _FONT_CANDIDATES:
        if p.exists():
            clean = str(p.resolve()).replace("\\", "/")
            return clean.replace(":", r"\:")
    return ""


def normalize_color(color: str | None, *, default: str = "0x1a1a2e") -> str:
    """Return lavfi/drawtext-friendly hex color (0xRRGGBB)."""
    if not color:
        return default
    value = color.strip()
    if value.startswith("#"):
        value = value[1:]
    if value.startswith("0x"):
        return value
    if len(value) == 6:
        return f"0x{value}"
    return default


def ken_burns_frame_count(duration_seconds: float, fps: int = FPS) -> int:
    """Total frames for zoompan given scene duration."""
    return max(int(round(duration_seconds * fps)), 1)


class VideoCompositor:
    """Build story videos from scene plans, assets, narration, and brand settings."""

    def render(
        self,
        *,
        scenes: list[ScenePlan],
        width: int,
        height: int,
        assets: list[Asset],
        brand: dict | None = None,
        narration: Narration | None = None,
    ) -> RenderOutput:
        brand = brand or {}
        asset_map = {asset.id: asset for asset in assets}
        total_duration = sum(scene.duration_seconds for scene in scenes) or 30.0

        with tempfile.TemporaryDirectory(prefix="mf-render-") as tmp:
            work = Path(tmp)
            local_assets = self._download_assets(asset_map, work)
            narration_path = self._download_narration(narration, work)
            logo_path = self._download_brand_file(brand.get("logo_path"), UPLOADS_BUCKET, work, "logo")
            music_path = self._download_brand_file(brand.get("music_path"), MUSIC_BUCKET, work, "music")
            music_volume = float(brand.get("music_volume") or 0.25)

            segments: list[Path] = []
            for index, scene in enumerate(scenes):
                segment = self._render_scene_segment(
                    scene=scene,
                    index=index,
                    work=work,
                    width=width,
                    height=height,
                    asset_map=asset_map,
                    local_assets=local_assets,
                    brand=brand,
                )
                segments.append(segment)

            if not segments:
                segments.append(
                    self._render_color_segment(
                        work / "fallback.mp4",
                        width,
                        height,
                        max(total_duration, 1.0),
                        "MediaForge",
                        normalize_color(brand.get("primary_color")),
                    )
                )

            concatenated = self._concat_segments(segments, work / "concat.mp4")
            branded = self._apply_brand_overlays(
                concatenated,
                work / "branded.mp4",
                width,
                height,
                logo_path,
                brand.get("watermark_text"),
            )
            final_bytes = self._mix_audio(
                branded,
                work,
                narration_path,
                music_path,
                music_volume,
                total_duration,
            )
            return RenderOutput(data=final_bytes, duration_seconds=total_duration)

    def _download_assets(self, asset_map: dict[uuid.UUID, Asset], work: Path) -> dict[uuid.UUID, Path]:
        local: dict[uuid.UUID, Path] = {}
        for asset_id, asset in asset_map.items():
            try:
                data = get_object(UPLOADS_BUCKET, asset.storage_path)
                suffix = Path(asset.original_filename).suffix or ".bin"
                path = work / f"asset_{asset_id}{suffix}"
                path.write_bytes(data)
                local[asset_id] = path
            except Exception as exc:
                log.warning("compositor.asset_download_failed", asset_id=str(asset_id), error=str(exc))
        return local

    @staticmethod
    def _download_narration(narration: Narration | None, work: Path) -> Path | None:
        if narration is None:
            return None
        audio_assets = getattr(narration, "audio_assets", None) or []
        if not audio_assets:
            return None
        audio = audio_assets[0]
        try:
            data = get_object(NARRATIONS_BUCKET, audio.storage_path)
            ext = f".{audio.format}" if audio.format else ".mp3"
            path = work / f"narration{ext}"
            path.write_bytes(data)
            return path
        except Exception as exc:
            log.warning("compositor.narration_download_failed", error=str(exc))
            return None

    @staticmethod
    def _download_brand_file(storage_path: str | None, bucket: str, work: Path, prefix: str) -> Path | None:
        if not storage_path:
            return None
        try:
            data = get_object(bucket, storage_path)
            suffix = Path(storage_path).suffix or ".bin"
            path = work / f"{prefix}{suffix}"
            path.write_bytes(data)
            return path
        except Exception as exc:
            log.warning("compositor.brand_file_download_failed", path=storage_path, error=str(exc))
            return None

    def _render_scene_segment(
        self,
        *,
        scene: ScenePlan,
        index: int,
        work: Path,
        width: int,
        height: int,
        asset_map: dict[uuid.UUID, Asset],
        local_assets: dict[uuid.UUID, Path],
        brand: dict,
    ) -> Path:
        duration = max(scene.duration_seconds, 1.0)
        output = work / f"scene_{index:03d}.mp4"
        primary = scene.primary_asset_id
        asset = asset_map.get(primary) if primary else None
        local_path = local_assets.get(primary) if primary else None

        title = self._scene_title(scene, brand)
        primary_color = normalize_color(brand.get("primary_color"))
        secondary_color = normalize_color(brand.get("secondary_color"), default="0x334155")

        if scene.scene_type in {
            SceneType.INTRO.value,
            SceneType.OUTRO.value,
            SceneType.TITLE_CARD.value,
        }:
            bg = primary_color if scene.scene_type == SceneType.INTRO.value else secondary_color
            if scene.scene_type == SceneType.OUTRO.value:
                bg = secondary_color
            return self._render_color_segment(output, width, height, duration, title, bg)

        if asset and local_path:
            if self._is_image(asset, local_path):
                return self._render_ken_burns(output, local_path, width, height, duration)
            if self._is_video(asset, local_path):
                return self._render_video_clip(output, local_path, width, height, duration)

        overlay = (scene.text_overlay or {}).get("headline") or scene.title
        return self._render_color_segment(output, width, height, duration, overlay, primary_color)

    @staticmethod
    def _scene_title(scene: ScenePlan, brand: dict) -> str:
        if scene.scene_type == SceneType.INTRO.value and brand.get("intro_title"):
            return str(brand["intro_title"])
        if scene.scene_type == SceneType.OUTRO.value and brand.get("outro_title"):
            return str(brand["outro_title"])
        return scene.title

    @staticmethod
    def _is_image(asset: Asset, path: Path) -> bool:
        if asset.file_type == AssetType.IMAGE.value:
            return True
        return path.suffix.lower() in IMAGE_EXTENSIONS or asset.mime_type.startswith("image/")

    @staticmethod
    def _is_video(asset: Asset, path: Path) -> bool:
        if asset.file_type == AssetType.VIDEO.value:
            return True
        return path.suffix.lower() in VIDEO_EXTENSIONS or asset.mime_type.startswith("video/")

    def _render_color_segment(
        self,
        output: Path,
        width: int,
        height: int,
        duration: float,
        title: str,
        bg_color: str,
    ) -> Path:
        text = escape_drawtext(title[:120])
        font = _find_font()
        font_arg = f":fontfile='{font}'" if font else ""
        vf = (
            f"drawtext=text='{text}'{font_arg}:fontsize=44:fontcolor=white:"
            f"x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=black@0.5:boxborderw=10"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={bg_color}:s={width}x{height}:d={duration}:r={FPS}",
            "-vf",
            vf,
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-an",
            str(output),
        ]
        try:
            self._run_ffmpeg(cmd)
        except Exception as exc:
            log.warning("compositor.drawtext_failed_fallback_plain", error=str(exc))
            cmd_plain = [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c={bg_color}:s={width}x{height}:d={duration}:r={FPS}",
                "-pix_fmt",
                "yuv420p",
                "-c:v",
                "libx264",
                "-an",
                str(output),
            ]
            self._run_ffmpeg(cmd_plain)
        return output

    def _render_ken_burns(self, output: Path, image_path: Path, width: int, height: int, duration: float) -> Path:
        frames = ken_burns_frame_count(duration)
        zoom = (
            f"scale={width * 2}:{height * 2},"
            f"zoompan=z='min(zoom+0.0015,1.35)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={width}x{height}:fps={FPS}"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-vf",
            zoom,
            "-t",
            str(duration),
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-an",
            str(output),
        ]
        self._run_ffmpeg(cmd)
        return output

    def _render_video_clip(self, output: Path, video_path: Path, width: int, height: int, duration: float) -> Path:
        vf = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-t",
            str(duration),
            "-vf",
            vf,
            "-r",
            str(FPS),
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-an",
            str(output),
        ]
        self._run_ffmpeg(cmd)
        return output

    def _concat_segments(self, segments: list[Path], output: Path) -> Path:
        """Concatenate scene segments with cross-dissolve fade transitions.

        Uses FFmpeg's xfade filter (available since FFmpeg 4.3) for smooth 0.4-second
        dissolves between scenes. Falls back to hard-cut concat on older builds.
        """
        if len(segments) == 1:
            # Single scene — just copy it
            import shutil
            shutil.copy2(str(segments[0]), str(output))
            return output

        # Attempt xfade cross-dissolve chain
        try:
            return self._xfade_segments(segments, output)
        except Exception as exc:
            log.warning("compositor.xfade_failed_fallback_concat", error=str(exc))
            return self._plain_concat(segments, output)

    def _xfade_segments(self, segments: list[Path], output: Path) -> Path:
        """Chain scenes with xfade=transition=fade:duration=0.4.

        The xfade 'offset' parameter specifies the timestamp (in seconds) in the
        first input stream where the transition starts.  We probe each segment's
        actual duration so that offsets are always accurate regardless of
        differences between the scene plan and the rendered file length.
        """
        FADE_DUR = 0.4  # seconds — must be < min scene duration

        # Probe real durations so offsets are correct
        durations: list[float] = []
        for seg in segments:
            dur = self._probe_duration(seg)
            durations.append(max(dur, FADE_DUR + 0.1))

        inputs: list[str] = []
        for seg in segments:
            inputs += ["-i", str(seg)]

        # Build filter_complex with cumulative offset:
        # xfade starts at (sum_of_prior_durations - fade_duration) of the chain
        filter_parts: list[str] = []
        prev_label = "0:v"
        cumulative_offset = 0.0
        for i in range(1, len(segments)):
            cumulative_offset += durations[i - 1] - FADE_DUR
            offset = max(0.0, round(cumulative_offset, 3))
            out_label = f"v{i}"
            filter_parts.append(
                f"[{prev_label}][{i}:v]xfade=transition=fade:duration={FADE_DUR}:offset={offset}[{out_label}]"
            )
            prev_label = out_label

        cmd = [
            "ffmpeg", "-y",
            *inputs,
            "-filter_complex", ";".join(filter_parts),
            "-map", f"[{prev_label}]",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-an",
            str(output),
        ]
        self._run_ffmpeg(cmd)
        return output

    @staticmethod
    def _probe_duration(path: Path) -> float:
        """Return video duration in seconds via ffprobe (fallback: 8.0)."""
        try:
            import subprocess as _sp
            result = _sp.run(
                [
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(path),
                ],
                capture_output=True, text=True, timeout=10,
            )
            return float(result.stdout.strip())
        except Exception:
            return 8.0

    def _plain_concat(self, segments: list[Path], output: Path) -> Path:
        """Hard-cut concat fallback (no transitions)."""
        list_file = output.with_suffix(".txt")
        lines = [f"file '{seg.as_posix()}'" for seg in segments]
        list_file.write_text("\n".join(lines), encoding="utf-8")
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(output),
        ]
        self._run_ffmpeg(cmd)
        return output

    def _apply_brand_overlays(
        self,
        video_path: Path,
        output: Path,
        width: int,
        height: int,
        logo_path: Path | None,
        watermark_text: str | None,
    ) -> Path:
        filters: list[str] = []
        inputs = ["-i", str(video_path)]
        last_label = "0:v"

        if logo_path and logo_path.exists():
            logo_w = max(width // 8, 64)
            inputs.extend(["-i", str(logo_path)])
            filters.append(f"[1:v]scale={logo_w}:-1[logo]")
            filters.append(f"[{last_label}][logo]overlay=W-w-24:24[vlogo]")
            last_label = "vlogo"

        if watermark_text:
            text = escape_drawtext(watermark_text[:80])
            font = _find_font()
            font_arg = f":fontfile='{font}'" if font else ""
            filters.append(
                f"[{last_label}]drawtext=text='{text}'{font_arg}:fontsize=22:fontcolor=white@0.45:"
                f"x=w-text_w-24:y=h-text_h-24[vwm]"
            )
            last_label = "vwm"

        if not filters:
            return video_path

        cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", f"[{last_label}]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an", str(output)]
        self._run_ffmpeg(cmd)
        return output

    def _mix_audio(
        self,
        video_path: Path,
        work: Path,
        narration_path: Path | None,
        music_path: Path | None,
        music_volume: float,
        duration: float,
    ) -> bytes:
        output = work / "final.mp4"
        music_volume = max(0.0, min(music_volume, 1.0))

        if narration_path and music_path:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-i",
                str(narration_path),
                "-i",
                str(music_path),
                "-filter_complex",
                f"[1:a]volume=1.0[narr];[2:a]volume={music_volume},aloop=loop=-1:size=2e+09[music];"
                f"[narr][music]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-t",
                str(max(duration, 1.0)),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(output),
            ]
        elif narration_path:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-i",
                str(narration_path),
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-t",
                str(max(duration, 1.0)),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(output),
            ]
        elif music_path:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-i",
                str(music_path),
                "-filter_complex",
                f"[1:a]volume={music_volume},aloop=loop=-1:size=2e+09[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-t",
                str(max(duration, 1.0)),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(output),
            ]
        else:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(video_path),
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-map",
                "0:v",
                "-map",
                "1:a",
                "-t",
                str(max(duration, 1.0)),
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-shortest",
                str(output),
            ]

        self._run_ffmpeg(cmd)
        return output.read_bytes()

    @staticmethod
    def _run_ffmpeg(cmd: list[str]) -> None:
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except FileNotFoundError as exc:
            raise RuntimeError("ffmpeg is not installed or not on PATH") from exc
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or b"").decode("utf-8", errors="replace")[-500:]
            raise RuntimeError(f"ffmpeg failed: {stderr}") from exc
