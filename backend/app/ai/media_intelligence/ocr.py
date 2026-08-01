"""Tesseract OCR for images and video frames."""
from __future__ import annotations

from pathlib import Path

from app.ai.media_intelligence.schemas import OCRPlan, ScenePlan


class OCREngine:
    def extract_from_image(self, image_path: Path) -> list[OCRPlan]:
        text = self._run_tesseract(image_path)
        if not text:
            return []
        return [OCRPlan(detected_text=text, timestamp_seconds=0.0, confidence=0.7)]

    def extract_from_video(self, video_path: Path, scenes: list[ScenePlan]) -> list[OCRPlan]:
        try:
            import cv2
        except ImportError:
            return []

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            return []

        entries: list[OCRPlan] = []
        for scene in scenes:
            midpoint = (scene.start_seconds + scene.end_seconds) / 2
            cap.set(cv2.CAP_PROP_POS_MSEC, midpoint * 1000)
            ret, frame = cap.read()
            if not ret:
                continue
            temp = video_path.parent / f"ocr_{scene.rank}.jpg"
            cv2.imwrite(str(temp), frame)
            text = self._run_tesseract(temp)
            temp.unlink(missing_ok=True)
            if text:
                entries.append(
                    OCRPlan(detected_text=text, timestamp_seconds=midpoint, confidence=0.65)
                )
        cap.release()
        return entries

    @staticmethod
    def _run_tesseract(image_path: Path) -> str:
        try:
            import pytesseract
            from PIL import Image
        except ImportError:
            return ""

        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image)
            return " ".join(text.split())
        except Exception:
            return ""
