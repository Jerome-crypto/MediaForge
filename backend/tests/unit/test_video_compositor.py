"""Unit tests for video compositor helpers."""
from __future__ import annotations

import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.ai.video_studio.engine import StoryVideoEngine
from app.ai.video_studio.rendering.compositor import (
    RenderOutput,
    VideoCompositor,
    escape_drawtext,
    ken_burns_frame_count,
    normalize_color,
)
from app.ai.video_studio.rendering.service import VideoRenderService
from app.ai.video_studio.schemas import ScenePlan
from app.models.asset import Asset, AssetType
from app.models.story import Story
from app.models.video import SceneType


def test_escape_drawtext_special_chars():
    assert escape_drawtext("100% done") == "100\\% done"
    assert escape_drawtext("a:b") == "a\\:b"


def test_normalize_color_hex_formats():
    assert normalize_color("#15803D") == "0x15803D"
    assert normalize_color("15803D") == "0x15803D"
    assert normalize_color("0xFF00AA") == "0xFF00AA"
    assert normalize_color(None) == "0x1a1a2e"
    assert normalize_color("invalid") == "0x1a1a2e"


def test_ken_burns_frame_count():
    assert ken_burns_frame_count(5.0, fps=30) == 150
    assert ken_burns_frame_count(0.1, fps=30) == 3


def test_compositor_asset_type_detection():
    compositor = VideoCompositor()
    image = Asset(
        project_id=uuid.uuid4(),
        file_name="photo.jpg",
        original_filename="photo.jpg",
        file_type=AssetType.IMAGE.value,
        mime_type="image/jpeg",
        storage_path="p/photo.jpg",
        size=100,
    )
    video = Asset(
        project_id=uuid.uuid4(),
        file_name="clip.mp4",
        original_filename="clip.mp4",
        file_type=AssetType.VIDEO.value,
        mime_type="video/mp4",
        storage_path="p/clip.mp4",
        size=100,
    )
    assert compositor._is_image(image, Path("photo.jpg"))
    assert compositor._is_video(video, Path("clip.mp4"))


def test_apply_brand_overlays_skips_when_no_brand(tmp_path):
    compositor = VideoCompositor()
    video = tmp_path / "video.mp4"
    video.write_bytes(b"video")
    result = compositor._apply_brand_overlays(video, tmp_path / "out.mp4", 640, 360, None, None)
    assert result == video


def test_download_brand_file_missing_path():
    compositor = VideoCompositor()
    assert compositor._download_brand_file(None, "music", Path("/tmp"), "music") is None


def test_scene_title_uses_brand():
    compositor = VideoCompositor()
    intro = ScenePlan(
        rank=0,
        title="Intro",
        description=None,
        narrative_section=None,
        scene_type=SceneType.INTRO.value,
        duration_seconds=3,
        start_offset_seconds=0,
    )
    outro = ScenePlan(
        rank=9,
        title="Outro",
        description=None,
        narrative_section=None,
        scene_type=SceneType.OUTRO.value,
        duration_seconds=3,
        start_offset_seconds=27,
    )
    brand = {"intro_title": "Welcome", "outro_title": "Thank You"}
    assert compositor._scene_title(intro, brand) == "Welcome"
    assert compositor._scene_title(outro, brand) == "Thank You"


@patch("app.ai.video_studio.rendering.compositor.get_object", return_value=b"audio-bytes")
def test_download_narration_success(_mock_get, tmp_path):
    compositor = VideoCompositor()
    narration = MagicMock()
    audio = MagicMock(storage_path="narrations/track.mp3", format="mp3")
    narration.audio_assets = [audio]
    path = compositor._download_narration(narration, tmp_path)
    assert path is not None
    assert path.read_bytes() == b"audio-bytes"


@patch("app.ai.video_studio.rendering.compositor.get_object", return_value=b"fake")
def test_compositor_render_with_mocked_ffmpeg(_mock_get):
    compositor = VideoCompositor()

    def fake_ffmpeg(cmd):
        output_path = Path(cmd[-1])
        if output_path.suffix == ".mp4":
            output_path.write_bytes(b"\x00\x00\x00\x18ftypmp42")

    asset_id = uuid.uuid4()
    asset = Asset(
        project_id=uuid.uuid4(),
        file_name="photo.jpg",
        original_filename="photo.jpg",
        file_type=AssetType.IMAGE.value,
        mime_type="image/jpeg",
        storage_path="p/photo.jpg",
        size=100,
    )
    scenes = [
        ScenePlan(
            rank=0,
            title="Intro",
            description=None,
            narrative_section=None,
            scene_type=SceneType.INTRO.value,
            duration_seconds=2,
            start_offset_seconds=0,
            primary_asset_id=asset_id,
        ),
        ScenePlan(
            rank=1,
            title="Story",
            description=None,
            narrative_section="impact",
            scene_type=SceneType.IMAGE_SLIDESHOW.value,
            duration_seconds=3,
            start_offset_seconds=2,
            primary_asset_id=asset_id,
        ),
    ]
    with patch.object(compositor, "_run_ffmpeg", side_effect=fake_ffmpeg):
        result = compositor.render(
            scenes=scenes,
            width=640,
            height=360,
            assets=[asset],
            brand={"primary_color": "#15803D", "watermark_text": "Hope Foundation"},
        )
    assert isinstance(result, RenderOutput)
    assert result.duration_seconds == 5.0
    assert len(result.data) > 0


@patch.object(VideoCompositor, "_run_ffmpeg")
def test_mix_audio_narration_only(mock_ffmpeg, tmp_path):
    compositor = VideoCompositor()
    video = tmp_path / "video.mp4"
    video.write_bytes(b"video")
    narration = tmp_path / "narration.mp3"
    narration.write_bytes(b"audio")

    def fake_run(cmd):
        Path(cmd[-1]).write_bytes(b"final-mp4")

    mock_ffmpeg.side_effect = fake_run
    result = compositor._mix_audio(video, tmp_path, narration, None, 0.25, 10.0)
    assert result == b"final-mp4"
    mock_ffmpeg.assert_called_once()


@patch("app.ai.video_studio.engine.StoryVideoEngine._sync_with_narration", return_value=([], True))
def test_engine_passes_brand_and_narration_to_renderer(_mock_sync):
    render_service = MagicMock()
    render_service.render_project.return_value = []
    render_service.store_subtitle.return_value = "captions.srt"
    engine = StoryVideoEngine(render_service=render_service)
    story = Story(
        project_id=uuid.uuid4(),
        knowledge_record_id=uuid.uuid4(),
        story_type="impact_story",
        audience="donors",
        framework_type="challenge_action_impact",
        status="completed",
        progress_percent=100,
        arc_beginning="B",
        arc_challenge="C",
        arc_action="A",
        arc_result="R",
    )
    brand = {"intro_title": "Hi", "music_path": "tracks/bg.mp3", "music_volume": 0.3}
    engine.generate_video(
        project_id=uuid.uuid4(),
        video_project_id=uuid.uuid4(),
        story=story,
        assets=[],
        template_type="ngo_impact_story",
        aspect_ratios=["16_9"],
        resolution="1080p",
        brand=brand,
        narration=MagicMock(audio_assets=[]),
    )
    kwargs = render_service.render_project.call_args.kwargs
    assert kwargs["brand"] == brand
    assert kwargs["narration"] is not None


@patch("app.ai.video_studio.rendering.service.put_object")
@patch("app.ai.video_studio.rendering.service.signed_url", return_value="https://minio.test/render")
def test_render_service_falls_back_on_compositor_error(_mock_url, _mock_put):
    compositor = MagicMock()
    compositor.render.side_effect = RuntimeError("ffmpeg failed")
    service = VideoRenderService(compositor=compositor)

    renders = service.render_project(
        project_id=uuid.uuid4(),
        video_project_id=uuid.uuid4(),
        scenes=[],
        aspect_ratios=["16_9"],
        resolution="1080p",
        include_preview=False,
    )
    assert len(renders) == 1
    assert renders[0].file_size > 0
