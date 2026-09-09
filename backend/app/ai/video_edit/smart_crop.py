"""Smart face-aware crop for target aspect ratios."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.core.logging import get_logger

log = get_logger("mediaforge.video_edit.smart_crop")


@dataclass
class VideoDimensions:
    width: int
    height: int

    @property
    def aspect(self) -> float:
        return self.width / self.height if self.height else 1.0


@dataclass
class CropParams:
    crop_w: int
    crop_h: int
    crop_x: int
    crop_y: int
    scale_w: int
    scale_h: int

    def to_vf(self) -> str:
        return (
            f"crop={self.crop_w}:{self.crop_h}:{self.crop_x}:{self.crop_y},"
            f"scale={self.scale_w}:{self.scale_h}"
        )


_ASPECT_TARGETS: dict[str, tuple[int, int]] = {
    "16:9": (16, 9),
    "9:16": (9, 16),
    "1:1": (1, 1),
}

# Output resolution per aspect ratio (height fixed at 1080p equivalent)
_OUTPUT_DIMS: dict[str, tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
}


class SmartCrop:
    """
    Produces an FFmpeg crop+scale filter that reframes the video for the
    target aspect ratio, centring on the detected face if possible.

    Falls back to pure centre-crop when OpenCV or face detection fails.
    """

    def get_crop_params(
        self,
        video_path: Path,
        target_ratio: str,
    ) -> CropParams | None:
        """Return CropParams or None if no crop is needed."""
        dims = self._probe_dimensions(video_path)
        if dims is None:
            return None

        target_w_ratio, target_h_ratio = _ASPECT_TARGETS.get(target_ratio, (16, 9))
        out_w, out_h = _OUTPUT_DIMS.get(target_ratio, (1920, 1080))

        target_aspect = target_w_ratio / target_h_ratio
        source_aspect = dims.aspect

        # No crop needed if already correct ratio (within 2%)
        if abs(source_aspect - target_aspect) < 0.02:
            if dims.width == out_w and dims.height == out_h:
                return None

        # Calculate crop box
        if source_aspect > target_aspect:
            # Source is wider — crop sides
            crop_h = dims.height
            crop_w = round(crop_h * target_aspect)
        else:
            # Source is taller — crop top/bottom
            crop_w = dims.width
            crop_h = round(crop_w / target_aspect)

        # Try face-aware positioning
        face_cx = self._detect_face_centre_x(video_path, dims)
        face_cy = self._detect_face_centre_y(video_path, dims)

        # Compute crop origin
        if source_aspect > target_aspect:
            # Horizontal crop — centre on face X
            crop_x = max(0, min(dims.width - crop_w, face_cx - crop_w // 2))
            crop_y = 0
        else:
            # Vertical crop — centre on face Y (bias slightly above centre)
            crop_x = 0
            raw_y = face_cy - crop_h // 2
            crop_y = max(0, min(dims.height - crop_h, raw_y))

        # FFmpeg yuv420p requires even width, height, and offsets
        crop_w = crop_w - (crop_w % 2)
        crop_h = crop_h - (crop_h % 2)
        crop_x = crop_x - (crop_x % 2)
        crop_y = crop_y - (crop_y % 2)

        return CropParams(
            crop_w=crop_w,
            crop_h=crop_h,
            crop_x=crop_x,
            crop_y=crop_y,
            scale_w=out_w,
            scale_h=out_h,
        )

    # ── Probing ────────────────────────────────────────────────────────────────

    @staticmethod
    def _probe_dimensions(video_path: Path) -> VideoDimensions | None:
        cmd = [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=s=x:p=0",
            str(video_path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
            w, h = result.stdout.strip().split("x")
            return VideoDimensions(width=int(w), height=int(h))
        except Exception:
            return None

    def _detect_face_centre_x(self, video_path: Path, dims: VideoDimensions) -> int:
        """Return x-coordinate of detected face centre, or video centre as fallback."""
        face = self._run_face_detection(video_path)
        if face:
            fx, fy, fw, fh = face
            return fx + fw // 2
        return dims.width // 2

    def _detect_face_centre_y(self, video_path: Path, dims: VideoDimensions) -> int:
        face = self._run_face_detection(video_path)
        if face:
            fx, fy, fw, fh = face
            return fy + fh // 2
        # Bias slightly to upper-third for portrait shots
        return int(dims.height * 0.4)

    @staticmethod
    def _run_face_detection(video_path: Path) -> tuple[int, int, int, int] | None:
        """
        Extract a mid-point frame and run OpenCV Haar cascade face detection.
        Returns (x, y, w, h) of the largest face or None (falling back to center crop).
        """
        try:
            import cv2  # type: ignore[import]
            if not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
                return None

            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
                frame_path = f.name

            cmd = [
                "ffmpeg", "-y", "-ss", "2",
                "-i", str(video_path),
                "-frames:v", "1",
                "-q:v", "2",
                frame_path,
            ]
            try:
                subprocess.run(cmd, capture_output=True, timeout=15, check=False)
            except (FileNotFoundError, subprocess.TimeoutExpired):
                return None

            frame = cv2.imread(frame_path)
            if frame is None:
                return None

            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            cascade = cv2.CascadeClassifier(cascade_path)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(60, 60))

            if len(faces) == 0:
                return None

            # Return the largest detected face
            largest = max(faces, key=lambda f: f[2] * f[3])
            return tuple(int(v) for v in largest)  # type: ignore[return-value]
        except Exception as exc:
            log.debug("smart_crop.face_detection_fallback", error=str(exc))
            return None
