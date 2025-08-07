from backend.models.all import VideoSponsorshipJob, SponsoredSegment
from backend.repositories.all import (
    SponsoredSegmentRepository,
    VideoRepository,
    VideoMetadataRepository,
    GeneratedSponsorshipRepository,
    SponsorshipRepository,
    VideoSponsorshipJobRepository,
)
from backend.schemas.all import (
    VideoSponsorshipParams,
    VideoSponsorshipResponseSponsorships,
    VideoSponsorshipResponse,
    VideoSponsorshipResponseSegments,
    VideoSponsorshipJobResponse,
    JobStatus,
    VideoSponsorshipJobCreate,
    VideoSponsorshipJobUpdate,
)
from .video import create_video, extract_id_from_url, ensure_video_exists_on_youtube
from .sponsorship import get_sponsorships, create_sponsorships
from .sponsored_segments import get_sponsored_segments, get_or_create_sponsored_segments
from .video_metadata import get_or_extract_metadata
from .transcript import ensure_subtitles_filled
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from celery.result import AsyncResult


class VideoSponsorshipService:
    def __init__(
        self,
        video_repo: VideoRepository,
        sponsored_segment_repo: SponsoredSegmentRepository,
        video_metadata_repo: VideoMetadataRepository,
        sponsorship_repo: SponsorshipRepository,
        generated_sponsorship_repo: GeneratedSponsorshipRepository,
        video_sponsorship_job_repo: VideoSponsorshipJobRepository,
    ):
        self.video_repo: VideoRepository = video_repo()
        self.sponsored_segment_repo: SponsoredSegmentRepository = sponsored_segment_repo()
        self.video_metadata_repo: VideoMetadataRepository = video_metadata_repo()
        self.sponsorship_repo: SponsorshipRepository = sponsorship_repo()
        self.generated_sponsorship_repo: GeneratedSponsorshipRepository = (
            generated_sponsorship_repo()
        )
        self.video_sponsorship_job_repo: VideoSponsorshipJobRepository = (
            video_sponsorship_job_repo()
        )

    @classmethod
    def fresh_context(cls) -> "VideoSponsorshipService":
        from backend.repositories.all import (
            VideoRepository,
            SponsoredSegmentRepository,
            VideoMetadataRepository,
            SponsorshipRepository,
            GeneratedSponsorshipRepository,
            VideoSponsorshipJobRepository,
        )

        return cls(
            video_repo=lambda: VideoRepository(),
            sponsored_segment_repo=lambda: SponsoredSegmentRepository(),
            video_metadata_repo=lambda: VideoMetadataRepository(),
            sponsorship_repo=lambda: SponsorshipRepository(),
            generated_sponsorship_repo=lambda: GeneratedSponsorshipRepository(),
            video_sponsorship_job_repo=lambda: VideoSponsorshipJobRepository(),
        )

    async def get_sponsorships_response(
        self, sponsored_segments: list[SponsoredSegment], youtube_id: str, session: AsyncSession
    ) -> VideoSponsorshipResponse:
        segments_data = []
        for segment in sponsored_segments:
            sponsorships_data = []
            sponsorships = await get_sponsorships(
                self.sponsorship_repo, session, sponsored_segment_id=segment.id
            )
            for sponsorship in sponsorships:
                sponsorship_data = VideoSponsorshipResponseSponsorships(
                    sponsorship_id=sponsorship.id,
                    sponsor_name=sponsorship.sponsor_name,
                    sponsor_description=sponsorship.sponsor_description,
                    sponsor_links=sponsorship.sponsor_links,
                    sponsor_coupon_code=sponsorship.sponsor_coupon_code,
                    sponsor_offer=sponsorship.sponsor_offer,
                )
                sponsorships_data.append(sponsorship_data)
            segment_data = VideoSponsorshipResponseSegments(
                segment_id=segment.id,
                segment_start_time=segment.start_time,
                segment_end_time=segment.end_time,
                segment_sponsorships=sponsorships_data,
            )
            segments_data.append(segment_data)
        response = VideoSponsorshipResponse(youtube_id=youtube_id, sponsored_segments=segments_data)
        return response

    async def refresh_job(
        self, job: VideoSponsorshipJob, session: AsyncSession
    ) -> VideoSponsorshipJob:
        task_id = str(job.task_id)
        status = job.status
        result = AsyncResult(task_id)
        print("i am here")
        print(task_id)
        if result != status:
            if result.status == "FAILURE":
                data = VideoSponsorshipJobUpdate(status="FAILURE", error_message=str(result.result))
            else:
                data = VideoSponsorshipJobUpdate(status=result.status)
            await self.video_sponsorship_job_repo.update(job.id, data, session)
            job = await self.video_sponsorship_job_repo.get_by_id(job.id, session)
            return job

    async def get_job_response(
        self, job: VideoSponsorshipJob, session: AsyncSession
    ) -> VideoSponsorshipJobResponse:
        await self.refresh_job(job, session)
        return VideoSponsorshipJobResponse(
            task_id=job.task_id,
            created_at=job.created_at,
            updated_at=job.updated_at,
            youtube_id=job.youtube_id,
            status=job.status,
            error_message=job.error_message,
        )

    async def fetch_video_sponsorships(
        self, params: VideoSponsorshipParams, session: AsyncSession, is_create: bool = False
    ) -> VideoSponsorshipResponse | VideoSponsorshipJobResponse:
        if params.video_uuid:
            video = await self.video_repo.get_by_id(params.video_uuid, session)
        else:
            if params.youtube_id:
                youtube_id = params.youtube_id
            else:
                youtube_id = await extract_id_from_url(params.youtube_url)
            youtube_id = await ensure_video_exists_on_youtube(youtube_id)
            video = await self.video_repo.get_by_youtube_id(youtube_id, session)

        if not video:
            if not is_create:
                raise HTTPException(status_code=404, detail="Video not found.")
            else:
                if params.video_uuid:
                    raise HTTPException(status_code=404, detail="Video not found.")
                else:
                    job = await self.trigger_create_task(youtube_id, session)
                    response = await self.get_job_response(job, session)
                    return response

        sponsorships = await get_sponsorships(self.sponsorship_repo, session, video_id=video.id)
        if sponsorships:
            sponsored_segments = await get_sponsored_segments(
                session, self.sponsored_segment_repo, video_id=video.id
            )
            response = await self.get_sponsorships_response(
                sponsored_segments, video.youtube_id, session
            )
            return response
        else:
            job = await self.video_sponsorship_job_repo.get_by_youtube_id(
                youtube_id=video.youtube_id, session=session
            )
            if job:
                if job.status == JobStatus.SUCCESS:
                    response = await self.get_sponsorships_response([], video.youtube_id, session)
                    return response
                else:
                    response = await self.get_job_response(job, session)
                    return response
            if not job:
                if not is_create:
                    raise HTTPException(status_code=404, detail="Sponsorships not found.")
                else:
                    job = await self.trigger_create_task(youtube_id, session)
                    response = await self.get_job_response(job, session)
                    print("responding")
                    return response

    async def trigger_create_task(
        self, youtube_id: str, session: AsyncSession
    ) -> VideoSponsorshipJob:
        from backend.worker.tasks import process_create_video_sponsorships

        task = process_create_video_sponsorships.delay(youtube_id)
        task_data = VideoSponsorshipJobCreate(youtube_id=youtube_id, task_id=task.id)
        job = await self.video_sponsorship_job_repo.add(task_data, session)
        return job

    async def create_video_sponsorships(self, youtube_id: str, session: AsyncSession):
        video = await self.video_repo.get_by_youtube_id(youtube_id, session)
        if not video:
            video = await create_video(youtube_id, self.video_repo, session)

        try:
            sponsored_segments = await get_or_create_sponsored_segments(
                video, session, self.sponsored_segment_repo
            )
        except HTTPException as e:
            if e.status_code == 404:
                response = await self.get_sponsorships_response([], video.youtube_id, session)
                return response
            else:
                raise e
        key_metadata, video_metadata = await get_or_extract_metadata(
            video, self.video_repo, self.video_metadata_repo, session
        )
        sponsored_segments = await ensure_subtitles_filled(
            sponsored_segments,
            video_metadata,
            video,
            self.sponsored_segment_repo,
            self.video_repo,
            self.video_metadata_repo,
            session,
        )
        sponsorships = await create_sponsorships(
            sponsored_segments,
            key_metadata,
            self.sponsorship_repo,
            self.generated_sponsorship_repo,
            session,
        )
        if sponsorships:
            response = await self.get_sponsorships_response(
                sponsored_segments, video.youtube_id, session
            )
            return response
        else:
            raise HTTPException(status_code=404, detail="Sponsorships could not be created.")
