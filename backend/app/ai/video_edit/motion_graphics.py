"""Motion graphics engine — FFmpeg drawtext lower-thirds and title overlays."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.motion_graphics")

# Paths to look for fonts (Windows + Linux)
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
            # In FFmpeg filter expressions, colons MUST be escaped (e.g. C\: on Windows)
            return clean.replace(":", r"\:")
    return ""


def _hex_to_ffmpeg_color(hex_colour: str, alpha_hex: str = "FF") -> str:
    """Convert web hex #RRGGBB to FFmpeg 0xAARRGGBB format."""
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        h = "15803D"
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"0x{alpha_hex}{r}{g}{b}"


def _escape(text: str) -> str:
    """Escape special characters for FFmpeg drawtext filter value."""
    text = text.replace("\\", "\\\\")
    text = text.replace("'", "\\'")
    text = text.replace(":", "\\:")
    text = text.replace("%", "\\%")
    text = text.replace("[", "\\[")
    text = text.replace("]", "\\]")
    return text


@dataclass
class MotionGraphicsConfig:
    """Configuration for motion graphics overlays."""
    title: str = ""
    speaker_name: str = ""
    speaker_role: str = ""
    show_intro: bool = True
    show_lower_third: bool = True
    accent_colour: str = "#15803D"
    intro_start: float = 0.5
    intro_end: float = 3.5
    lower_third_start: float = 1.0
    lower_third_end: float = 7.0

    def is_empty(self) -> bool:
        return not self.title and not self.speaker_name and not self.speaker_role


class MotionGraphicsEngine:
    """
    Generates FFmpeg ``drawtext`` / ``drawbox`` video filter strings for:
    - Intro title overlay (fades in + out)
    - Lower-third speaker name card (name + role)

    All filters are plain ``-vf`` chain fragments so they slot naturally into
    the existing single-pass render pipeline in ``editor.py``.
    """

    def build_drawtext_vf(
        self,
        config: MotionGraphicsConfig,
        video_width: int = 1920,
        video_height: int = 1080,
    ) -> list[str]:
        """Return a list of FFmpeg filter strings to append to vf_parts."""
        if config.is_empty():
            return []

        filters: list[str] = []
        font = _find_font()
        font_arg = f":fontfile='{font}'" if font else ""

        accent = _hex_to_ffmpeg_color(config.accent_colour, "FF")
        accent_semi = _hex_to_ffmpeg_color(config.accent_colour, "CC")
        white = "0xFFFFFFFF"
        box_bg = "0xCC000000"

        # ── Intro Title ───────────────────────────────────────────────────────
        if config.show_intro and config.title:
            t_start = config.intro_start
            t_end = config.intro_end
            fade_dur = 0.5
            title_text = _escape(config.title)
            title_size = max(48, video_height // 20)

            alpha_expr = (
                f"if(between(t,{t_start},{t_start+fade_dur}),"
                f"(t-{t_start})/{fade_dur},"
                f"if(between(t,{t_end-fade_dur},{t_end}),"
                f"({t_end}-t)/{fade_dur},"
                f"if(between(t,{t_start+fade_dur},{t_end-fade_dur}),1,0)))"
            )

            # Accent underline bar
            bar_h = max(4, video_height // 200)
            bar_y_expr = f"(h/2)+{title_size // 2 + 8}"
            filters.append(
                f"drawbox=x=0:y={bar_y_expr}:w=iw:h={bar_h}:"
                f"color={accent_semi}@1:t=fill:"
                f"enable='between(t,{t_start},{t_end})'"
            )
            filters.append(
                f"drawtext=text='{title_text}'{font_arg}"
                f":fontsize={title_size}:fontcolor={white}"
                f":x=(w-text_w)/2:y=(h-text_h)/2"
                f":shadowcolor=0x88000000:shadowx=2:shadowy=2"
                f":alpha='{alpha_expr}'"
            )

        # ── Lower Third ───────────────────────────────────────────────────────
        if config.show_lower_third and config.speaker_name:
            lt_start = config.lower_third_start
            lt_end = config.lower_third_end
            fade_dur = 0.4

            name_text = _escape(config.speaker_name)
            role_text = _escape(config.speaker_role) if config.speaker_role else ""

            name_size = max(36, video_height // 28)
            role_size = max(24, video_height // 44)

            box_y = int(video_height * 0.72)
            box_h = name_size + (role_size + 8 if role_text else 0) + 24
            box_w = min(video_width - 80, max(400, video_width // 3))

            alpha_expr = (
                f"if(between(t,{lt_start},{lt_start+fade_dur}),"
                f"(t-{lt_start})/{fade_dur},"
                f"if(between(t,{lt_end-fade_dur},{lt_end}),"
                f"({lt_end}-t)/{fade_dur},"
                f"if(between(t,{lt_start+fade_dur},{lt_end-fade_dur}),1,0)))"
            )
            enable_expr = f"between(t,{lt_start},{lt_end})"

            filters.append(
                f"drawbox=x=40:y={box_y}:w={box_w}:h={box_h}:"
                f"color={box_bg}@1:t=fill:enable='{enable_expr}'"
            )
            filters.append(
                f"drawbox=x=40:y={box_y}:w=6:h={box_h}:"
                f"color={accent}@1:t=fill:enable='{enable_expr}'"
            )
            filters.append(
                f"drawtext=text='{name_text}'{font_arg}"
                f":fontsize={name_size}:fontcolor={white}"
                f":x=56:y={box_y + 10}"
                f":alpha='{alpha_expr}'"
            )
            if role_text:
                role_colour = _hex_to_ffmpeg_color(config.accent_colour, "FF")
                filters.append(
                    f"drawtext=text='{role_text}'{font_arg}"
                    f":fontsize={role_size}:fontcolor={role_colour}"
                    f":x=56:y={box_y + name_size + 16}"
                    f":alpha='{alpha_expr}'"
                )

        if filters:
            log.info(
                "motion_graphics.built",
                filters=len(filters),
                intro=config.show_intro and bool(config.title),
                lower_third=config.show_lower_third and bool(config.speaker_name),
            )

        return filters
