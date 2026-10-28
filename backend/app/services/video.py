"""Story video application service."""
from __future__ import annotations

import json
import uuid

from app.ai.video_studio.engine import StoryVideoEngine
from app.core.errors import NotFoundError, ValidationError
from app.models.story import StoryStatus
from app.models.video import VideoAspectRatio, VideoProject, VideoResolution, VideoTemplateType
from app.models.voice import NarrationStatus
from app.repositories.asset import AssetRepository
from app.repositories.project import ProjectRepository
from app.repositories.story import StoryRepository
from app.repositories.video import VideoProjectRepository
from app.repositories.voice import NarrationRepository
from app.schemas.video import (
    GenerateVideoRequest,
    GenerateVideoResponse,
    RegenerateVideoRequest,
    SubtitleFileResponse,
    VideoJobResponse,
    VideoProjectListResponse,
    VideoProjectResponse,
    VideoRenderResponse,
    VideoSceneAssetResponse,
    VideoSceneResponse,
    VideoScoreResponse,
)
from app.storage.minio import PREVIEWS_BUCKET, RENDERS_BUCKET, SUBTITLES_BUCKET, signed_url


class VideoProjectService:
    def __init__(
        self,
        video_repo: VideoProjectRepository,
        project_repo: ProjectRepository,
        story_repo: StoryRepository,
        narration_repo: NarrationRepository,
        asset_repo: AssetRepository,
        engine: StoryVideoEngine | None = None,
    ) -> None:
        self._videos = video_repo
        self._projects = project_repo
        self._stories = story_repo
        self._narrations = narration_repo
        self._assets = asset_repo
        self._engine = engine or StoryVideoEngine()

    async def generate(self, owner_id: uuid.UUID, payload: GenerateVideoRequest) -> GenerateVideoResponse:
        project = await self._projects.get_by_id_for_owner(payload.project_id, owner_id)
        if project is None:
            raise NotFoundError("project not found")

        template_type = self._normalize_template(payload.template_type)
        aspect_ratios = self._normalize_aspect_ratios(payload.aspect_ratios)
        resolution = self._normalize_resolution(payload.resolution)

        story = None
        if payload.story_id:
            story = await self._stories.get_by_id_for_owner(payload.story_id, owner_id)
            if story is None:
                # Bridge: check if payload.story_id points to a generated_content row
                from app.repositories.generated_content import GeneratedContentRepository
                content_repo = GeneratedContentRepository(self._videos._session)
                content = await content_repo.get_by_id_for_owner(payload.story_id, owner_id)
                if content:
                    story = await self._adapt_content_to_story(content, project)

        if story is None:
            existing_stories = await self._stories.list_for_project(payload.project_id, owner_id)
            if existing_stories:
                story = existing_stories[0]
            else:
                from app.repositories.generated_content import GeneratedContentRepository
                content_repo = GeneratedContentRepository(self._videos._session)
                proj_contents = await content_repo.list_for_project(payload.project_id, owner_id)
                story_content = next((c for c in proj_contents if c.content_type in ("story", "transcript", "documentary", "blog")), None)
                if story_content:
                    story = await self._adapt_content_to_story(story_content, project)
                else:
                    story = await self._create_default_project_story(project)

        if story.status != StoryStatus.COMPLETED.value:
            story.status = StoryStatus.COMPLETED.value
            await self._stories._session.flush()

        narration = None
        if payload.narration_id:
            narration = await self._narrations.get_by_id_for_owner(payload.narration_id, owner_id)

        self._validate_template(template_type)
        self._validate_aspect_ratios(aspect_ratios)
        self._validate_resolution(resolution)

        brand = payload.brand.model_dump(exclude_none=True) if payload.brand else None

        if payload.background:
            pending = await self._videos.create_pending(
                project_id=payload.project_id,
                story_id=story.id,
                narration_id=payload.narration_id,
                template_type=template_type,
                aspect_ratios=aspect_ratios,
                resolution=resolution,
                brand=brand,
            )
            dispatched = False
            try:
                from app.workers.jobs.video import enqueue_story_video_generation
                enqueue_story_video_generation(str(pending.id))
                dispatched = True
            except Exception:
                pass

            from app.core.config import get_settings
            if not dispatched or getattr(get_settings(), "worker_sync_fallback", True):
                from app.services.video_runner import VideoProjectRunner
                runner = VideoProjectRunner()
                import asyncio
                asyncio.create_task(asyncio.to_thread(runner.run_generation, str(pending.id)))
            return GenerateVideoResponse(item=self._to_response(pending), enqueued=True)

        assets = await self._assets.list_for_project(payload.project_id, owner_id)
        pending = await self._videos.create_pending(
            project_id=payload.project_id,
            story_id=story.id,
            narration_id=payload.narration_id,
            template_type=template_type,
            aspect_ratios=aspect_ratios,
            resolution=resolution,
            brand=brand,
        )
        pending.status = "processing"
        generated = self._engine.generate_video(
            project_id=payload.project_id,
            video_project_id=pending.id,
            story=story,
            assets=assets,
            template_type=template_type,
            aspect_ratios=aspect_ratios,
            resolution=resolution,
            narration=narration,
            brand=brand,
        )
        saved = await self._videos.save_generation(pending, generated)
        loaded = await self._videos.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("video project not found after save")
        return GenerateVideoResponse(item=self._to_response(loaded), enqueued=False)

    async def get_by_id(self, owner_id: uuid.UUID, video_project_id: uuid.UUID) -> VideoProjectResponse:
        record = await self._videos.get_by_id_for_owner(video_project_id, owner_id)
        if record is None:
            raise NotFoundError("video project not found")
        return self._to_response(record)

    async def list_for_project(
        self, owner_id: uuid.UUID, project_id: uuid.UUID
    ) -> VideoProjectListResponse:
        items = await self._videos.list_for_project(project_id, owner_id)
        return VideoProjectListResponse(items=[self._to_response(item) for item in items], total=len(items))

    async def regenerate(self, owner_id: uuid.UUID, payload: RegenerateVideoRequest) -> VideoProjectResponse:
        record = await self._videos.get_by_id_for_owner(payload.video_project_id, owner_id)
        if record is None:
            raise NotFoundError("video project not found")

        template_type = payload.template_type or record.template_type
        aspect_ratios = payload.aspect_ratios or json.loads(record.aspect_ratios_json)
        resolution = payload.resolution or record.resolution
        self._validate_template(template_type)
        self._validate_aspect_ratios(aspect_ratios)
        self._validate_resolution(resolution)

        story = await self._stories.get_by_id_for_owner(record.story_id, owner_id)
        if story is None:
            raise NotFoundError("story not found")
        narration = None
        if record.narration_id:
            narration = await self._narrations.get_by_id_for_owner(record.narration_id, owner_id)
        assets = await self._assets.list_for_project(record.project_id, owner_id)
        brand = json.loads(record.brand_json) if record.brand_json else None

        record.template_type = template_type
        record.aspect_ratios_json = json.dumps(aspect_ratios)
        record.resolution = resolution
        record.status = "processing"
        generated = self._engine.generate_video(
            project_id=record.project_id,
            video_project_id=record.id,
            story=story,
            assets=assets,
            template_type=template_type,
            aspect_ratios=aspect_ratios,
            resolution=resolution,
            narration=narration,
            brand=brand,
        )
        saved = await self._videos.save_generation(record, generated)
        loaded = await self._videos.get_by_id_for_owner(saved.id, owner_id)
        if loaded is None:
            raise NotFoundError("video project not found after save")
        return self._to_response(loaded)

    async def delete(self, owner_id: uuid.UUID, video_project_id: uuid.UUID) -> None:
        record = await self._videos.get_by_id_for_owner(video_project_id, owner_id)
        if record is None:
            raise NotFoundError("video project not found")
        await self._videos.delete(record)

    @classmethod
    def _normalize_template(cls, template_type: str) -> str:
        allowed = {item.value for item in VideoTemplateType}
        if template_type in allowed:
            return template_type
        aliases = {
            "documentary": VideoTemplateType.PROJECT_SHOWCASE.value,
            "story": VideoTemplateType.COMMUNITY_STORY.value,
            "social": VideoTemplateType.BUSINESS_STORY.value,
            "marketing": VideoTemplateType.BUSINESS_STORY.value,
            "education": VideoTemplateType.SCHOOL_EVENT.value,
            "news": VideoTemplateType.PROJECT_SHOWCASE.value,
            "highlights": VideoTemplateType.SCHOOL_EVENT.value,
            "professional": VideoTemplateType.PROJECT_SHOWCASE.value,
            "inspirational": VideoTemplateType.NGO_IMPACT_STORY.value,
            "community": VideoTemplateType.COMMUNITY_STORY.value,
        }
        return aliases.get(template_type.lower() if template_type else "", VideoTemplateType.PROJECT_SHOWCASE.value)

    @classmethod
    def _normalize_aspect_ratios(cls, aspect_ratios: list[str]) -> list[str]:
        allowed = {item.value for item in VideoAspectRatio}
        normalized = []
        for r in aspect_ratios or ["16_9"]:
            clean = str(r).replace(":", "_").strip()
            if clean in allowed:
                normalized.append(clean)
            elif clean in ("16_9", "16:9"):
                normalized.append(VideoAspectRatio.LANDSCAPE_16_9.value)
            elif clean in ("9_16", "9:16"):
                normalized.append(VideoAspectRatio.PORTRAIT_9_16.value)
            elif clean in ("1_1", "1:1"):
                normalized.append(VideoAspectRatio.SQUARE_1_1.value)
        return normalized or [VideoAspectRatio.LANDSCAPE_16_9.value]

    @classmethod
    def _normalize_resolution(cls, resolution: str) -> str:
        allowed = {item.value for item in VideoResolution}
        if resolution in allowed:
            return resolution
        return VideoResolution.FULL_HD_1080P.value

    async def _adapt_content_to_story(self, content, project) -> Story:
        from app.ai.storytelling.schemas import StoryGenerationResult, StoryVersionResult
        text = ""
        if content.versions:
            text = content.versions[0].content
        p_title = project.title or "Project Story"
        p_desc = project.description or "A compelling story narrative."

        gen_result = StoryGenerationResult(
            story_type="impact_story",
            audience="general",
            framework_type="challenge_action_impact",
            arc_beginning=f"Opening: The journey of {p_title}.",
            arc_conflict=f"Challenge: {p_desc[:200]}",
            arc_challenge=f"Key obstacles and community context in {p_title}.",
            arc_action=f"Actions taken to realize {p_title}.",
            arc_result=f"Impact and outcomes achieved through {p_title}.",
            arc_future_direction=f"Continuing progress and future horizons for {p_title}.",
            versions=[
                StoryVersionResult(
                    version="full",
                    title=f"{p_title} Story",
                    content=text or f"# {p_title}\n\n{p_desc}",
                    metadata={"source": "generated_content", "content_id": str(content.id)},
                )
            ],
            quotes=[],
        )
        record = await self._stories.create_pending(
            project_id=project.id,
            knowledge_record_id=content.knowledge_record_id,
            story_type="impact_story",
            audience="general",
            framework_type="challenge_action_impact",
        )
        return await self._stories.save_generation(record, gen_result)

    async def _create_default_project_story(self, project) -> Story:
        from app.ai.storytelling.schemas import StoryGenerationResult, StoryVersionResult
        p_title = project.title or "Project Story"
        p_desc = project.description or "A compelling story narrative."

        gen_result = StoryGenerationResult(
            story_type="project_showcase",
            audience="general",
            framework_type="challenge_action_impact",
            arc_beginning=f"Opening: Introducing {p_title}.",
            arc_conflict=f"The mission behind {p_title}.",
            arc_challenge=f"Key challenges in {p_title}.",
            arc_action=f"Solutions developed for {p_title}.",
            arc_result=f"The results and community impact of {p_title}.",
            arc_future_direction=f"The next phase of {p_title}.",
            versions=[
                StoryVersionResult(
                    version="full",
                    title=f"{p_title} Story",
                    content=f"# {p_title}\n\n{p_desc}",
                    metadata={"source": "project_fallback"},
                )
            ],
            quotes=[],
        )
        record = await self._stories.create_pending(
            project_id=project.id,
            knowledge_record_id=None,
            story_type="project_showcase",
            audience="general",
            framework_type="challenge_action_impact",
        )
        return await self._stories.save_generation(record, gen_result)

    @staticmethod
    def _validate_template(template_type: str) -> None:
        allowed = {item.value for item in VideoTemplateType}
        if template_type not in allowed:
            raise ValidationError(f"invalid template_type. allowed: {sorted(allowed)}")

    @staticmethod
    def _validate_aspect_ratios(aspect_ratios: list[str]) -> None:
        allowed = {item.value for item in VideoAspectRatio}
        if not aspect_ratios:
            raise ValidationError("aspect_ratios cannot be empty")
        for ratio in aspect_ratios:
            if ratio not in allowed:
                raise ValidationError(f"invalid aspect ratio: {ratio}")

    @staticmethod
    def _validate_resolution(resolution: str) -> None:
        allowed = {item.value for item in VideoResolution}
        if resolution not in allowed:
            raise ValidationError(f"invalid resolution. allowed: {sorted(allowed)}")

    @staticmethod
    def _subtitle_bucket(path: str) -> str:
        return SUBTITLES_BUCKET

    @staticmethod
    def _render_bucket(render_type: str) -> str:
        from app.models.video import VideoRenderType

        return PREVIEWS_BUCKET if render_type == VideoRenderType.PREVIEW.value else RENDERS_BUCKET

    @classmethod
    def _to_response(cls, record: VideoProject) -> VideoProjectResponse:
        scenes = record.__dict__.get("scenes") or []
        renders = record.__dict__.get("renders") or []
        subtitles = record.__dict__.get("subtitles") or []
        jobs = record.__dict__.get("jobs") or []
        scores = record.__dict__.get("scores") or []
        return VideoProjectResponse(
            id=record.id,
            project_id=record.project_id,
            story_id=record.story_id,
            narration_id=record.narration_id,
            template_type=record.template_type,
            aspect_ratios_json=record.aspect_ratios_json,
            resolution=record.resolution,
            brand_json=record.brand_json,
            video_plan_json=record.video_plan_json,
            status=record.status,
            progress_percent=record.progress_percent,
            error_message=record.error_message,
            scenes=[
                VideoSceneResponse(
                    id=scene.id,
                    rank=scene.rank,
                    title=scene.title,
                    description=scene.description,
                    narrative_section=scene.narrative_section,
                    scene_type=scene.scene_type,
                    duration_seconds=scene.duration_seconds,
                    start_offset_seconds=scene.start_offset_seconds,
                    text_overlay_json=scene.text_overlay_json,
                    primary_asset_id=scene.primary_asset_id,
                    matched_assets=[
                        VideoSceneAssetResponse(
                            id=item.id,
                            asset_id=item.asset_id,
                            match_score=item.match_score,
                            match_reason=item.match_reason,
                        )
                        for item in (scene.__dict__.get("matched_assets") or [])
                    ],
                )
                for scene in sorted(scenes, key=lambda s: s.rank)
            ],
            renders=[
                VideoRenderResponse(
                    id=item.id,
                    render_type=item.render_type,
                    aspect_ratio=item.aspect_ratio,
                    resolution=item.resolution,
                    format=item.format,
                    storage_path=item.storage_path,
                    duration_seconds=item.duration_seconds,
                    file_size=item.file_size,
                    content_type=item.content_type,
                    width=item.width,
                    height=item.height,
                    download_url=signed_url(cls._render_bucket(item.render_type), item.storage_path),
                )
                for item in renders
            ],
            subtitles=[
                SubtitleFileResponse(
                    id=item.id,
                    format=item.format,
                    language=item.language,
                    storage_path=item.storage_path,
                    download_url=signed_url(SUBTITLES_BUCKET, item.storage_path),
                )
                for item in subtitles
            ],
            jobs=[
                VideoJobResponse(
                    id=item.id,
                    job_type=item.job_type,
                    status=item.status,
                    progress_percent=item.progress_percent,
                    error_message=item.error_message,
                )
                for item in jobs
            ],
            scores=[
                VideoScoreResponse(
                    id=item.id,
                    scene_coverage=item.scene_coverage,
                    narration_alignment=item.narration_alignment,
                    text_visibility=item.text_visibility,
                    asset_utilization=item.asset_utilization,
                    story_flow=item.story_flow,
                    overall_score=item.overall_score,
                    analysis_notes=item.analysis_notes,
                )
                for item in scores
            ],
        )
