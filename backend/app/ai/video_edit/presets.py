"""Edit presets — caption style + color grade + aspect ratio bundles."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

AspectRatio = Literal["16:9", "9:16", "1:1"]


@dataclass(frozen=True)
class CaptionStyle:
    font_name: str = "Arial"
    font_size: int = 52
    # ASS colour: &HAABBGGRR
    primary_colour: str = "&H00FFFFFF"     # white
    outline_colour: str = "&H00000000"     # black
    back_colour: str = "&H80000000"        # semi-transparent black
    bold: bool = True
    outline: float = 2.5
    shadow: float = 1.0
    # Position: 2=bottom-center  5=center  8=top-center
    alignment: int = 2
    margin_v: int = 40
    # Karaoke word highlight colour (&HAABBGGRR)
    karaoke_colour: str = "&H0000FFFF"     # yellow highlight
    # Words per caption line
    words_per_line: int = 6
    max_lines: int = 2


@dataclass(frozen=True)
class ColorGrade:
    """FFmpeg eq + optional extras."""
    brightness: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0
    gamma: float = 1.0
    # Optional raw vf additions appended after eq
    extra_vf: str = ""


@dataclass(frozen=True)
class EditPreset:
    name: str
    display_name: str
    description: str
    caption: CaptionStyle
    grade: ColorGrade
    aspect_ratio: AspectRatio
    # Audio loudness normalisation target (EBU R128 LUFS)
    target_lufs: float = -16.0
    # Silence removal
    silence_threshold_db: float = -35.0
    silence_min_duration_s: float = 0.6
    # Background blur strength (0 = disabled, 1–30 = blur radius)
    bg_blur_radius: int = 0


# ── Preset definitions ─────────────────────────────────────────────────────────

PRESETS: dict[str, EditPreset] = {
    "podcast": EditPreset(
        name="podcast",
        display_name="Podcast",
        description="Warm, natural look. Bottom captions. Great for long-form conversations.",
        caption=CaptionStyle(
            font_name="Arial",
            font_size=48,
            primary_colour="&H00FFFFFF",
            back_colour="&HA0000000",
            karaoke_colour="&H0000D7FF",   # amber
            alignment=2,
            margin_v=50,
        ),
        grade=ColorGrade(brightness=0.02, contrast=1.05, saturation=1.1, gamma=0.98),
        aspect_ratio="16:9",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.7,
    ),

    "social_reel": EditPreset(
        name="social_reel",
        display_name="Social Reel",
        description="Bold, vibrant 9:16 for TikTok/Reels/Shorts. Word-pop captions center-screen.",
        caption=CaptionStyle(
            font_name="Impact",
            font_size=68,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&H00000000",
            outline=3.0,
            shadow=2.0,
            alignment=5,           # center of screen
            margin_v=0,
            karaoke_colour="&H001BFFFD",   # hot cyan
            words_per_line=4,
        ),
        grade=ColorGrade(
            brightness=0.05, contrast=1.15, saturation=1.4, gamma=0.95,
            extra_vf="curves=r='0/0 0.5/0.55 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.45 1/0.95'",
        ),
        aspect_ratio="9:16",
        target_lufs=-14.0,
        silence_threshold_db=-30.0,
        silence_min_duration_s=0.5,
        bg_blur_radius=20,
    ),

    "documentary": EditPreset(
        name="documentary",
        display_name="Documentary",
        description="Cinematic cool grade. Lower-third serif captions. Ideal for NGO/donor audiences.",
        caption=CaptionStyle(
            font_name="Georgia",
            font_size=44,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00101010",
            back_colour="&HC8101010",
            outline=1.5,
            shadow=0.5,
            alignment=2,
            margin_v=60,
            karaoke_colour="&H00E8E8E8",   # light grey
            words_per_line=8,
            max_lines=2,
        ),
        grade=ColorGrade(
            brightness=-0.02, contrast=1.1, saturation=0.85, gamma=1.05,
            extra_vf="curves=all='0/0 0.5/0.48 1/0.93',vignette=angle=PI/5:mode=backward",
        ),
        aspect_ratio="16:9",
        target_lufs=-18.0,
        silence_threshold_db=-38.0,
        silence_min_duration_s=0.8,
    ),

    "corporate": EditPreset(
        name="corporate",
        display_name="Corporate",
        description="Neutral, sharp look. Clean bottom captions. For stakeholder presentations.",
        caption=CaptionStyle(
            font_name="Calibri",
            font_size=46,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&HA0002147",      # dark navy box
            outline=2.0,
            shadow=0.5,
            alignment=2,
            margin_v=45,
            karaoke_colour="&H00FFD700",   # gold
            words_per_line=7,
        ),
        grade=ColorGrade(
            brightness=0.03, contrast=1.08, saturation=0.95, gamma=1.0,
            extra_vf="unsharp=5:5:0.8:3:3:0",
        ),
        aspect_ratio="16:9",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.6,
    ),

    "ngo_awareness": EditPreset(
        name="ngo_awareness",
        display_name="NGO Awareness",
        description="Warm, empathetic square format. Large accessible captions for advocacy campaigns.",
        caption=CaptionStyle(
            font_name="Arial",
            font_size=56,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&HB4003B00",      # deep green box
            bold=True,
            outline=2.5,
            shadow=1.5,
            alignment=2,
            margin_v=40,
            karaoke_colour="&H0064FF64",   # green highlight
            words_per_line=5,
        ),
        grade=ColorGrade(brightness=0.04, contrast=1.02, saturation=1.15, gamma=0.97),
        aspect_ratio="1:1",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.6,
    ),
}


def get_preset(name: str) -> EditPreset:
    if name not in PRESETS:
        available = ", ".join(PRESETS)
        raise ValueError(f"unknown preset '{name}'. Available: {available}")
    return PRESETS[name]
