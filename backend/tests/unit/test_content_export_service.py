"""Unit tests for content export service."""
from __future__ import annotations

from app.ai.content_studio.exports.service import ContentExportService
from app.models.generated_content import ContentVersion, GeneratedContent


def test_export_txt_and_markdown():
    content = GeneratedContent(
        project_id=None,  # type: ignore[arg-type]
        knowledge_record_id=None,  # type: ignore[arg-type]
        content_type="blog_article",
        tone="professional",
        status="completed",
        progress_percent=100,
    )
    content.versions = [
        ContentVersion(
            generated_content_id=content.id,
            version="short",
            title="Title",
            content="Body text",
            metadata_json='{"cta": "Read more"}',
        )
    ]

    exporter = ContentExportService()
    txt, mime, ext = exporter.export(content, export_format="txt")
    assert ext == "txt"
    assert b"Body text" in txt
    assert mime == "text/plain"

    md, _, ext_md = exporter.export(content, export_format="markdown")
    assert ext_md == "md"
    assert b"## Short" in md


def test_export_docx():
    content = GeneratedContent(
        project_id=None,  # type: ignore[arg-type]
        knowledge_record_id=None,  # type: ignore[arg-type]
        content_type="impact_story",
        tone="inspirational",
        status="completed",
        progress_percent=100,
    )
    content.versions = [
        ContentVersion(
            generated_content_id=content.id,
            version="long",
            title="Impact",
            content="Story content",
            metadata_json=None,
        )
    ]
    data, mime, ext = ContentExportService().export(content, export_format="docx")
    assert ext == "docx"
    assert mime.startswith("application/vnd.openxmlformats")
    assert len(data) > 100
