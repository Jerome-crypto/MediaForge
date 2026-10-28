"""Edit presets — caption style + color grade + aspect ratio bundles."""
from __future__ import annotations

from dataclasses import dataclass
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


NAMED_CAPTION_STYLES: dict[str, CaptionStyle] = {
    # 1. Viral TikTok / Reels Word-Pop: Big bold Impact, bright yellow pop, centered
    "viral_pop": CaptionStyle(
        font_name="Impact",
        font_size=64,
        primary_colour="&H00FFFFFF",
        outline_colour="&H00000000",
        back_colour="&H00000000",
        bold=True,
        outline=3.5,
        shadow=2.0,
        alignment=5,        # center of screen
        margin_v=0,
        karaoke_colour="&H0000FFFF",  # neon yellow highlight
        words_per_line=3,   # punchy 3-word chunks
        max_lines=1,
    ),
    # 2. Clean Minimalist Pill Box: Modern dark rounded background box, amber accent
    "clean_box": CaptionStyle(
        font_name="Arial",
        font_size=46,
        primary_colour="&H00FFFFFF",
        outline_colour="&H00000000",
        back_colour="&HA0000000",      # dark pill box
        bold=True,
        outline=1.5,
        shadow=0.0,
        alignment=2,        # bottom-center
        margin_v=60,
        karaoke_colour="&H0000D7FF",  # amber
        words_per_line=5,
        max_lines=2,
    ),
    # 3. Cyber Neon: Electric pink/cyan glow for podcasts & high energy
    "cyber_neon": CaptionStyle(
        font_name="Impact",
        font_size=62,
        primary_colour="&H00FFFFFF",
        outline_colour="&H004B0082",  # deep indigo border
        back_colour="&H00000000",
        bold=True,
        outline=3.0,
        shadow=2.5,
        alignment=5,
        margin_v=0,
        karaoke_colour="&H00FF00FF",  # magenta / electric pink
        words_per_line=3,
        max_lines=1,
    ),
    # 4. Cinematic Serif: Elegant Georgia typography, lower-third
    "cinematic_serif": CaptionStyle(
        font_name="Georgia",
        font_size=44,
        primary_colour="&H00FFFFFF",
        outline_colour="&H00151515",
        back_colour="&HB0101010",
        bold=True,
        outline=1.8,
        shadow=1.0,
        alignment=2,
        margin_v=50,
        karaoke_colour="&H0038BDF8",  # sky blue highlight
        words_per_line=6,
        max_lines=2,
    ),
    # 5. Classic Subtitles: Standard broadcast subtitles
    "classic_sub": CaptionStyle(
        font_name="Arial",
        font_size=42,
        primary_colour="&H00FFFFFF",
        outline_colour="&H00000000",
        back_colour="&H00000000",
        bold=False,
        outline=2.0,
        shadow=1.0,
        alignment=2,
        margin_v=35,
        karaoke_colour="&H0000FFFF",
        words_per_line=7,
        max_lines=2,
    ),
}


def get_caption_style(name: str | None) -> CaptionStyle | None:
    if not name:
        return None
    return NAMED_CAPTION_STYLES.get(name.lower().strip())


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
    # ── 16:9 Presets ──────────────────────────────────────────────────────────
    "podcast": EditPreset(
        name="podcast",
        display_name="Podcast (Natural)",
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

    "podcast_vibrant": EditPreset(
        name="podcast_vibrant",
        display_name="Podcast (Vibrant)",
        description="High-energy vibrant look with punchy bottom captions.",
        caption=CaptionStyle(
            font_name="Arial",
            font_size=48,
            primary_colour="&H00FFFFFF",
            back_colour="&HA0000000",
            karaoke_colour="&H001BFFFD",   # cyan
            alignment=2,
            margin_v=50,
        ),
        grade=ColorGrade(
            brightness=0.04, contrast=1.15, saturation=1.35, gamma=0.96,
            extra_vf="curves=r='0/0 0.5/0.54 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.46 1/0.96'",
        ),
        aspect_ratio="16:9",
        target_lufs=-15.0,
        silence_threshold_db=-32.0,
        silence_min_duration_s=0.6,
    ),

    "documentary": EditPreset(
        name="documentary",
        display_name="Documentary (Cinematic)",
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
            brightness=-0.02, contrast=1.1, saturation=0.88, gamma=1.04,
            extra_vf="curves=all='0/0 0.5/0.48 1/0.93',vignette=angle=PI/5:mode=backward",
        ),
        aspect_ratio="16:9",
        target_lufs=-18.0,
        silence_threshold_db=-38.0,
        silence_min_duration_s=0.8,
    ),

    "documentary_none": EditPreset(
        name="documentary_none",
        display_name="Documentary (Original Color)",
        description="Clean original colors with lower-third serif captions.",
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
            karaoke_colour="&H0000FFFF",
            words_per_line=8,
            max_lines=2,
        ),
        grade=ColorGrade(brightness=0.0, contrast=1.0, saturation=1.0, gamma=1.0),
        aspect_ratio="16:9",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.7,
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

    # ── 9:16 Social Reel Presets ──────────────────────────────────────────────
    "social_reel": EditPreset(
        name="social_reel",
        display_name="Social Reel (Vibrant)",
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
            brightness=0.04, contrast=1.15, saturation=1.35, gamma=0.96,
            extra_vf="curves=r='0/0 0.5/0.54 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.46 1/0.96'",
        ),
        aspect_ratio="9:16",
        target_lufs=-14.0,
        silence_threshold_db=-30.0,
        silence_min_duration_s=0.5,
        bg_blur_radius=0,
    ),

    "social_reel_cinematic": EditPreset(
        name="social_reel_cinematic",
        display_name="Social Reel (Cinematic)",
        description="Cinematic warm tone 9:16 with bold word-pop center captions.",
        caption=CaptionStyle(
            font_name="Impact",
            font_size=68,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&H00000000",
            outline=3.0,
            shadow=2.0,
            alignment=5,
            margin_v=0,
            karaoke_colour="&H0000D7FF",   # amber
            words_per_line=4,
        ),
        grade=ColorGrade(
            brightness=-0.02, contrast=1.1, saturation=0.92, gamma=1.04,
            extra_vf="curves=all='0/0 0.5/0.48 1/0.93'",
        ),
        aspect_ratio="9:16",
        target_lufs=-14.0,
        silence_threshold_db=-30.0,
        silence_min_duration_s=0.5,
        bg_blur_radius=0,
    ),

    "social_reel_natural": EditPreset(
        name="social_reel_natural",
        display_name="Social Reel (Natural)",
        description="Natural documentary look 9:16 with center word-pop captions.",
        caption=CaptionStyle(
            font_name="Impact",
            font_size=68,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&H00000000",
            outline=3.0,
            shadow=2.0,
            alignment=5,
            margin_v=0,
            karaoke_colour="&H0000FFFF",   # yellow
            words_per_line=4,
        ),
        grade=ColorGrade(brightness=0.01, contrast=1.03, saturation=1.05, gamma=1.0),
        aspect_ratio="9:16",
        target_lufs=-14.0,
        silence_threshold_db=-30.0,
        silence_min_duration_s=0.5,
        bg_blur_radius=0,
    ),

    "social_reel_none": EditPreset(
        name="social_reel_none",
        display_name="Social Reel (Original Colors)",
        description="Original colors with 9:16 smart crop and center word-pop captions.",
        caption=CaptionStyle(
            font_name="Impact",
            font_size=68,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&H00000000",
            outline=3.0,
            shadow=2.0,
            alignment=5,
            margin_v=0,
            karaoke_colour="&H0000FFFF",   # yellow
            words_per_line=4,
        ),
        grade=ColorGrade(brightness=0.0, contrast=1.0, saturation=1.0, gamma=1.0),
        aspect_ratio="9:16",
        target_lufs=-14.0,
        silence_threshold_db=-30.0,
        silence_min_duration_s=0.5,
        bg_blur_radius=0,
    ),

    # ── 1:1 Square Presets ────────────────────────────────────────────────────
    "ngo_awareness": EditPreset(
        name="ngo_awareness",
        display_name="NGO Awareness (Natural)",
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
        grade=ColorGrade(brightness=0.03, contrast=1.03, saturation=1.1, gamma=0.98),
        aspect_ratio="1:1",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.6,
    ),

    "square_vibrant": EditPreset(
        name="square_vibrant",
        display_name="Square (Vibrant)",
        description="Vibrant social look in 1:1 square format with bold captions.",
        caption=CaptionStyle(
            font_name="Arial",
            font_size=56,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&HA0000000",
            bold=True,
            outline=2.5,
            shadow=1.5,
            alignment=2,
            margin_v=40,
            karaoke_colour="&H001BFFFD",
            words_per_line=5,
        ),
        grade=ColorGrade(
            brightness=0.04, contrast=1.15, saturation=1.35, gamma=0.96,
            extra_vf="curves=r='0/0 0.5/0.54 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.46 1/0.96'",
        ),
        aspect_ratio="1:1",
        target_lufs=-15.0,
        silence_threshold_db=-32.0,
        silence_min_duration_s=0.6,
    ),

    "square_cinematic": EditPreset(
        name="square_cinematic",
        display_name="Square (Cinematic)",
        description="Cinematic warm tone square video with stylish subtitles.",
        caption=CaptionStyle(
            font_name="Georgia",
            font_size=50,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00101010",
            back_colour="&HC8101010",
            outline=1.8,
            shadow=0.8,
            alignment=2,
            margin_v=45,
            karaoke_colour="&H0000D7FF",
            words_per_line=6,
        ),
        grade=ColorGrade(
            brightness=-0.02, contrast=1.1, saturation=0.9, gamma=1.04,
            extra_vf="curves=all='0/0 0.5/0.48 1/0.93'",
        ),
        aspect_ratio="1:1",
        target_lufs=-16.0,
        silence_threshold_db=-35.0,
        silence_min_duration_s=0.7,
    ),

    "square_none": EditPreset(
        name="square_none",
        display_name="Square (Original Colors)",
        description="Clean original colors in 1:1 format with bold subtitles.",
        caption=CaptionStyle(
            font_name="Arial",
            font_size=56,
            primary_colour="&H00FFFFFF",
            outline_colour="&H00000000",
            back_colour="&H80000000",
            bold=True,
            outline=2.5,
            shadow=1.5,
            alignment=2,
            margin_v=40,
            karaoke_colour="&H0000FFFF",
            words_per_line=5,
        ),
        grade=ColorGrade(brightness=0.0, contrast=1.0, saturation=1.0, gamma=1.0),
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
