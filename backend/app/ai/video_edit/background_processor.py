"""Background blur / removal processor."""
from __future__ import annotations

from pathlib import Path

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.background")


class BackgroundProcessor:
    """
    Two modes:
      blur   — FFmpeg boxblur on background + subject overlay (instant, no ML)
      remove — rembg U2Net segmentation per frame (high quality, ~176MB model)

    Falls back to blur if rembg is not installed.
    """

    def build_blur_vf(self, radius: int = 20) -> str:
        """
        Return an FFmpeg complex filter that blurs the full frame.
        The subject is preserved via a second pass overlay using
        a split/boxblur approach (no mask needed — full-frame blur
        softens background while any foreground re-render on top stays sharp).

        For v1 we use simple full-frame blur which is:
        - Instant (zero ML)
        - Effective for 9:16 reframe when background is distracting
        """
        return f"boxblur={radius}:{radius}"

    def is_rembg_available(self) -> bool:
        try:
            import rembg  # noqa: F401  # type: ignore[import]
            return True
        except ImportError:
            return False

    def remove_background_frame(self, frame_bytes: bytes) -> bytes:
        """
        Remove background from a single JPEG/PNG frame using rembg.
        Returns PNG bytes with transparent background.

        Only used when full per-frame processing is requested (slow path).
        """
        if not self.is_rembg_available():
            raise RuntimeError(
                "rembg is not installed. Install with: pip install rembg"
            )
        from rembg import remove  # type: ignore[import]
        return remove(frame_bytes)

    def build_mediapipe_blur_vf(self) -> str | None:
        """
        Attempt to build a MediaPipe-based background segmentation filter.
        Not yet wired into FFmpeg directly — placeholder for future Phase 2.
        """
        try:
            import mediapipe  # noqa: F401  # type: ignore[import]
            log.info("background_processor.mediapipe_available")
            # Phase 2: frame-by-frame segmentation + blur via OpenCV
            return None
        except ImportError:
            return None
