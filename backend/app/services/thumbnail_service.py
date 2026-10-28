"""Automated High-Impact Thumbnail Generator for YouTube, TikTok, and Social Media."""
from __future__ import annotations

import asyncio
import os
import subprocess
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from sqlalchemy import select as sa_select

from app.core.config import ensure_ffmpeg_in_path
from app.core.errors import NotFoundError, ValidationError
from app.core.logging import get_logger
from app.db.sync_session import sync_session_scope
from app.models.asset import Asset, AssetType
from app.schemas.thumbnail import GenerateThumbnailRequest, ThumbnailResponse
from app.storage.minio import (
    OUTPUTS_BUCKET,
    UPLOADS_BUCKET,
    download_file,
    signed_url,
    upload_file,
)

log = get_logger("mediaforge.services.thumbnail")

# Common TrueType font paths across platforms
FONT_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",  # Arial Bold
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/calibrib.ttf",
    "C:/Windows/Fonts/calibri.ttf",
    "C:/Windows/Fonts/seguisb.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "arial.ttf",
]


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Attempt to load a clean TrueType font or fallback to default."""
    for font_path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size=size)  # type: ignore[call-arg]
    except Exception:
        return ImageFont.load_default()


@dataclass(slots=True)
class ThemePalette:
    name: str
    headline_color: tuple[int, int, int]
    subtitle_color: tuple[int, int, int]
    badge_bg: tuple[int, int, int]
    badge_fg: tuple[int, int, int]
    shadow_color: tuple[int, int, int, int]
    accent_bar_color: tuple[int, int, int]


THEMES: dict[str, ThemePalette] = {
    "bold_yellow": ThemePalette(
        name="bold_yellow",
        headline_color=(250, 204, 21),    # Vibrant Yellow (#FACC15)
        subtitle_color=(241, 245, 249),    # Bright Slate
        badge_bg=(220, 38, 38),            # Punchy Red
        badge_fg=(255, 255, 255),
        shadow_color=(0, 0, 0, 220),
        accent_bar_color=(250, 204, 21),
    ),
    "clean_white": ThemePalette(
        name="clean_white",
        headline_color=(255, 255, 255),    # Pure White
        subtitle_color=(148, 163, 184),    # Muted Slate
        badge_bg=(16, 185, 129),           # Emerald
        badge_fg=(255, 255, 255),
        shadow_color=(0, 0, 0, 240),
        accent_bar_color=(16, 185, 129),
    ),
    "neon_cyber": ThemePalette(
        name="neon_cyber",
        headline_color=(6, 182, 212),      # Cyan (#06B6D4)
        subtitle_color=(244, 114, 182),    # Neon Pink
        badge_bg=(139, 92, 246),           # Purple
        badge_fg=(255, 255, 255),
        shadow_color=(0, 0, 0, 250),
        accent_bar_color=(236, 72, 153),
    ),
    "minimal_dark": ThemePalette(
        name="minimal_dark",
        headline_color=(248, 250, 252),    # Off-white
        subtitle_color=(203, 213, 225),    # Light grey
        badge_bg=(30, 41, 59),             # Dark Slate
        badge_fg=(248, 250, 252),
        shadow_color=(0, 0, 0, 200),
        accent_bar_color=(99, 102, 241),
    ),
}


class ThumbnailService:
    """Extracts keyframes and composes click-worthy thumbnails using FFmpeg and Pillow."""

    def __init__(self) -> None:
        pass

    async def generate_thumbnail(
        self,
        owner_id: uuid.UUID,
        request: GenerateThumbnailRequest,
    ) -> ThumbnailResponse:
        """Asynchronous wrapper that runs generation in thread pool."""
        return await asyncio.to_thread(self.generate_thumbnail_sync, request)

    def generate_thumbnail_sync(
        self,
        request: GenerateThumbnailRequest,
    ) -> ThumbnailResponse:
        """Synchronously extracts keyframe, designs graphic, and saves to MinIO."""
        ensure_ffmpeg_in_path()
        project_id = request.project_id
        target_asset_id = request.asset_id

        # Determine canvas dimensions
        aspect = request.aspect_ratio.strip()
        if aspect == "9:16":
            target_w, target_h = 1080, 1920
        elif aspect == "1:1":
            target_w, target_h = 1080, 1080
        else:
            aspect = "16:9"
            target_w, target_h = 1280, 720

        with sync_session_scope() as session:
            # Resolve source asset
            target_asset: Asset | None = None
            if target_asset_id:
                target_asset = session.execute(
                    sa_select(Asset).where(Asset.id == target_asset_id)
                ).scalar_one_or_none()
            else:
                # Find first video or image asset in project
                assets = session.execute(
                    sa_select(Asset).where(Asset.project_id == project_id)
                ).scalars().all()
                video_asset = next((a for a in assets if a.file_type == AssetType.VIDEO.value), None)
                image_asset = next((a for a in assets if a.file_type == AssetType.IMAGE.value), None)
                target_asset = video_asset or image_asset

            with tempfile.TemporaryDirectory(prefix="mf-thumb-") as tmp:
                work_dir = Path(tmp)
                base_img_path = work_dir / "base_frame.jpg"

                if target_asset and target_asset.file_type == AssetType.VIDEO.value:
                    # Download video source and extract keyframe with FFmpeg
                    src_video = work_dir / f"video_{target_asset.id}.mp4"
                    download_file(UPLOADS_BUCKET, target_asset.storage_path, src_video)
                    timestamp = request.timestamp_seconds if request.timestamp_seconds is not None else 5.0
                    self._extract_video_frame(src_video, timestamp, base_img_path)
                elif target_asset and target_asset.file_type == AssetType.IMAGE.value:
                    download_file(UPLOADS_BUCKET, target_asset.storage_path, base_img_path)
                else:
                    # Generate modern abstract gradient background
                    self._create_gradient_background(target_w, target_h, base_img_path)

                # Render thumbnail graphic
                output_thumb_path = work_dir / "thumbnail.jpg"
                self._compose_thumbnail(
                    base_img_path=base_img_path,
                    output_path=output_thumb_path,
                    width=target_w,
                    height=target_h,
                    title=request.title,
                    subtitle=request.subtitle,
                    badge_text=request.badge_text,
                    style=request.style,
                )

                # Store output to MinIO
                thumb_id = uuid.uuid4()
                storage_path = f"thumbnails/{project_id}/{thumb_id}.jpg"
                upload_file(OUTPUTS_BUCKET, storage_path, output_thumb_path, content_type="image/jpeg")

                file_size = output_thumb_path.stat().st_size
                thumb_filename = f"thumbnail_{thumb_id.hex[:8]}.jpg"

                # Persist asset record in database
                new_asset = Asset(
                    id=thumb_id,
                    project_id=project_id,
                    file_name=thumb_filename,
                    original_filename=thumb_filename,
                    file_type=AssetType.IMAGE.value,
                    mime_type="image/jpeg",
                    storage_path=storage_path,
                    size=file_size,
                    processing_status="completed",
                )
                session.add(new_asset)
                session.commit()

                download_url = signed_url(OUTPUTS_BUCKET, storage_path)

                return ThumbnailResponse(
                    asset_id=thumb_id,
                    project_id=project_id,
                    download_url=download_url,
                    aspect_ratio=aspect,
                    width=target_w,
                    height=target_h,
                    file_size=file_size,
                    title=request.title,
                    file_name=thumb_filename,
                )

    def _extract_video_frame(self, video_path: Path, timestamp: float, output_image: Path) -> None:
        """Extract a single crisp frame from video using FFmpeg."""
        cmd = [
            "ffmpeg",
            "-y",
            "-ss", str(timestamp),
            "-i", str(video_path),
            "-vframes", "1",
            "-q:v", "2",
            str(output_image),
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except subprocess.CalledProcessError:
            # Fallback to timestamp 0.5s if chosen timestamp exceeded duration
            cmd_fallback = [
                "ffmpeg",
                "-y",
                "-ss", "0.5",
                "-i", str(video_path),
                "-vframes", "1",
                "-q:v", "2",
                str(output_image),
            ]
            subprocess.run(cmd_fallback, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)

    def _create_gradient_background(self, width: int, height: int, output_path: Path) -> None:
        """Create a dark, sleek gradient canvas if no source media exists."""
        img = Image.new("RGB", (width, height), (15, 23, 42))  # Slate 900
        draw = ImageDraw.Draw(img)
        # Vertical gradient to indigo
        for y in range(height):
            ratio = y / height
            r = int(15 + ratio * 30)
            g = int(23 + ratio * 20)
            b = int(42 + ratio * 60)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        img.save(output_path, "JPEG", quality=95)

    def _compose_thumbnail(
        self,
        base_img_path: Path,
        output_path: Path,
        width: int,
        height: int,
        title: str,
        subtitle: str | None,
        badge_text: str | None,
        style: str,
    ) -> None:
        """Compose modern high-contrast thumbnail with Pillow."""
        theme = THEMES.get(style, THEMES["bold_yellow"])

        # 1. Load and cover-fit base image
        try:
            base_img = Image.open(base_img_path).convert("RGBA")
        except Exception:
            base_img = Image.new("RGBA", (width, height), (15, 23, 42, 255))

        # Crop & scale to target aspect ratio (cover fit)
        src_w, src_h = base_img.size
        src_aspect = src_w / src_h
        target_aspect = width / height

        if src_aspect > target_aspect:
            # Source is wider: crop sides
            new_w = int(src_h * target_aspect)
            left = (src_w - new_w) // 2
            base_img = base_img.crop((left, 0, left + new_w, src_h))
        else:
            # Source is taller: crop top/bottom
            new_h = int(src_w / target_aspect)
            top = (src_h - new_h) // 2
            base_img = base_img.crop((0, top, src_w, top + new_h))

        base_img = base_img.resize((width, height), Image.Resampling.LANCZOS)

        # 2. Visual Punch: Slight contrast + color boost
        enhancer_contrast = ImageEnhance.Contrast(base_img)
        base_img = enhancer_contrast.enhance(1.15)
        enhancer_color = ImageEnhance.Color(base_img)
        base_img = enhancer_color.enhance(1.10)

        # 3. Vignette & Bottom-half dark gradient overlay for text readability
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw_overlay = ImageDraw.Draw(overlay)

        grad_start = int(height * 0.35)
        for y in range(grad_start, height):
            alpha = int(((y - grad_start) / (height - grad_start)) ** 1.3 * 225)
            draw_overlay.line([(0, y), (width, y)], fill=(0, 0, 0, alpha))

        # Top vignette for badge
        top_grad_end = int(height * 0.25)
        for y in range(top_grad_end):
            alpha = int((1.0 - (y / top_grad_end)) * 140)
            draw_overlay.line([(0, y), (width, y)], fill=(0, 0, 0, alpha))

        # Merge base and overlay
        composite = Image.alpha_composite(base_img, overlay)
        draw = ImageDraw.Draw(composite)

        # 4. Draw Accent Bar on Left
        bar_w = max(8, int(width * 0.008))
        draw.rectangle([(0, 0), (bar_w, height)], fill=theme.accent_bar_color)

        # 5. Measure and position Badge Pill
        padding_x = int(width * 0.05)
        current_y = int(height * 0.08)

        if badge_text:
            badge_font = _load_font(int(height * 0.038), bold=True)
            badge_label = badge_text.strip().upper()
            bbox = draw.textbbox((0, 0), badge_label, font=badge_font)
            bw = bbox[2] - bbox[0]
            bh = bbox[3] - bbox[1]

            pill_pad_x = int(bw * 0.18) + 14
            pill_pad_y = int(bh * 0.35) + 6
            pill_rect = [
                padding_x,
                current_y,
                padding_x + bw + pill_pad_x * 2,
                current_y + bh + pill_pad_y * 2,
            ]
            draw.rounded_rectangle(pill_rect, radius=8, fill=theme.badge_bg)
            draw.text(
                (padding_x + pill_pad_x, current_y + pill_pad_y - 2),
                badge_label,
                font=badge_font,
                fill=theme.badge_fg,
            )

        # 6. Headline & Subtitle Layout
        title_font_size = int(height * 0.09) if height <= 1080 else int(height * 0.055)
        title_font = _load_font(title_font_size, bold=True)

        # Wrap title text nicely
        max_text_width = int(width * 0.88)
        wrapped_lines = self._wrap_text(title.strip(), title_font, max_text_width, draw)

        # Compute bottom placement so text anchors nicely above bottom margin
        line_height = int(title_font_size * 1.25)
        total_title_height = len(wrapped_lines) * line_height

        subtitle_lines: list[str] = []
        sub_font_size = int(title_font_size * 0.45)
        sub_font = _load_font(sub_font_size, bold=False)
        sub_line_height = int(sub_font_size * 1.3)

        if subtitle:
            subtitle_lines = self._wrap_text(subtitle.strip(), sub_font, max_text_width, draw)

        total_sub_height = len(subtitle_lines) * sub_line_height if subtitle_lines else 0
        bottom_margin = int(height * 0.08)
        start_title_y = height - bottom_margin - total_sub_height - total_title_height - 10

        # Draw Title Lines with Drop Shadows for depth
        text_y = start_title_y
        for line in wrapped_lines:
            # Drop shadow
            shadow_offset = max(3, int(height * 0.005))
            for ox, oy in [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, shadow_offset), (shadow_offset, shadow_offset)]:
                draw.text(
                    (padding_x + ox, text_y + oy),
                    line,
                    font=title_font,
                    fill=(0, 0, 0, 240),
                )
            # Main headline text
            draw.text(
                (padding_x, text_y),
                line,
                font=title_font,
                fill=theme.headline_color,
            )
            text_y += line_height

        # Draw Subtitle Lines
        text_y += 6
        for line in subtitle_lines:
            draw.text(
                (padding_x + 2, text_y + 2),
                line,
                font=sub_font,
                fill=(0, 0, 0, 220),
            )
            draw.text(
                (padding_x, text_y),
                line,
                font=sub_font,
                fill=theme.subtitle_color,
            )
            text_y += sub_line_height

        # 7. Subtle MediaForge Branding Watermark in Bottom-Right
        brand_font = _load_font(max(12, int(height * 0.024)), bold=True)
        brand_text = "⚡ MediaForge"
        b_bbox = draw.textbbox((0, 0), brand_text, font=brand_font)
        bw = b_bbox[2] - b_bbox[0]
        bx = width - bw - int(width * 0.04)
        by = height - int(height * 0.04)
        draw.text((bx + 1, by + 1), brand_text, font=brand_font, fill=(0, 0, 0, 180))
        draw.text((bx, by), brand_text, font=brand_font, fill=(203, 213, 225, 200))

        # Save final output as high-quality JPEG
        rgb_composite = composite.convert("RGB")
        rgb_composite.save(output_path, "JPEG", quality=95, optimize=True)

    def _wrap_text(
        self,
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        max_width: int,
        draw: ImageDraw.ImageDraw,
    ) -> list[str]:
        """Wrap words so text lines do not exceed max_width."""
        words = text.split()
        if not words:
            return []

        lines: list[str] = []
        current_line: list[str] = []

        for word in words:
            test_line = " ".join(current_line + [word])
            bbox = draw.textbbox((0, 0), test_line, font=font)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(" ".join(current_line))
                    current_line = [word]
                else:
                    lines.append(word)
                    current_line = []

        if current_line:
            lines.append(" ".join(current_line))

        return lines
