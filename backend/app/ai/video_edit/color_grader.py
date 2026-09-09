"""FFmpeg color grading filter builder."""
from __future__ import annotations

from app.ai.video_edit.presets import ColorGrade


class ColorGrader:
    """
    Builds the FFmpeg -vf filter chain for color grading.

    Uses FFmpeg's built-in filters only — zero Python dependencies.
    eq      → brightness / contrast / saturation / gamma
    curves  → cinematic S-curve or warm/cool shift
    vignette → subtle focus pull to centre
    unsharp → sharpening / clarity boost
    """

    def build_vf(self, grade: ColorGrade) -> str:
        """Return a comma-joined FFmpeg video filter string, or empty string if neutral."""
        if (
            abs(grade.brightness) < 1e-4
            and abs(grade.contrast - 1.0) < 1e-4
            and abs(grade.saturation - 1.0) < 1e-4
            and abs(grade.gamma - 1.0) < 1e-4
            and not grade.extra_vf
        ):
            return ""

        parts: list[str] = []

        eq = (
            f"eq=brightness={grade.brightness:.3f}"
            f":contrast={grade.contrast:.3f}"
            f":saturation={grade.saturation:.3f}"
            f":gamma={grade.gamma:.3f}"
        )
        parts.append(eq)

        if grade.extra_vf:
            parts.append(grade.extra_vf)

        return ",".join(parts)

    def build_full_vf(self, grade: ColorGrade, ass_path: str | None = None) -> str:
        """
        Build complete video filter chain including optional ASS subtitle overlay.
        The ASS filter MUST come last in the chain.
        """
        filters = self.build_vf(grade)
        if ass_path:
            # Escape Windows backslashes and colons for FFmpeg filter syntax
            escaped = ass_path.replace("\\", "/").replace(":", "\\:")
            ass_filter = f"ass='{escaped}'"
            filters = f"{filters},{ass_filter}" if filters else ass_filter
        return filters
