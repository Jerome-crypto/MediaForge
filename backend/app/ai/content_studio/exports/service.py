"""Export generated content to TXT, Markdown, and DOCX."""
from __future__ import annotations

import io
from typing import Literal

from app.models.generated_content import ContentVersion, GeneratedContent

ExportFormat = Literal["txt", "markdown", "docx"]


class ContentExportService:
    def export(
        self,
        content: GeneratedContent,
        *,
        export_format: ExportFormat,
    ) -> tuple[bytes, str, str]:
        if export_format == "txt":
            return self._export_txt(content), "text/plain", "txt"
        if export_format == "markdown":
            return self._export_markdown(content), "text/markdown", "md"
        if export_format == "docx":
            return (
                self._export_docx(content),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "docx",
            )
        raise ValueError(f"unsupported export format: {export_format}")

    def _export_txt(self, content: GeneratedContent) -> bytes:
        lines = [
            f"Content Type: {content.content_type}",
            f"Tone: {content.tone}",
            "",
        ]
        for version in sorted(content.versions, key=lambda v: v.version):
            lines.extend(self._version_lines(version, markdown=False))
        return "\n".join(lines).encode("utf-8")

    def _export_markdown(self, content: GeneratedContent) -> bytes:
        lines = [
            f"# {content.content_type.replace('_', ' ').title()}",
            "",
            f"**Tone:** {content.tone}",
            "",
        ]
        for version in sorted(content.versions, key=lambda v: v.version):
            lines.extend(self._version_lines(version, markdown=True))
        return "\n".join(lines).encode("utf-8")

    def _export_docx(self, content: GeneratedContent) -> bytes:
        from docx import Document

        doc = Document()
        doc.add_heading(content.content_type.replace("_", " ").title(), level=1)
        doc.add_paragraph(f"Tone: {content.tone}")

        for version in sorted(content.versions, key=lambda v: v.version):
            heading = version.title or version.version.title()
            doc.add_heading(f"{version.version.title()}: {heading}", level=2)
            doc.add_paragraph(version.content)
            if version.metadata_json:
                doc.add_paragraph(f"Metadata: {version.metadata_json}")

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def _version_lines(version: ContentVersion, *, markdown: bool) -> list[str]:
        heading = version.title or version.version.title()
        if markdown:
            lines = [f"## {version.version.title()}: {heading}", "", version.content, ""]
        else:
            lines = [f"=== {version.version.upper()}: {heading} ===", version.content, ""]
        if version.metadata_json:
            lines.append(f"Metadata: {version.metadata_json}")
            lines.append("")
        return lines
