from pydantic import BaseModel, PastDatetime
from uuid import UUID
from backend.models.video_sponsorship_job import JobStatus


class VideoSponsorshipJobCreate(BaseModel):
    youtube_id: str
    task_id: UUID
    status: JobStatus = JobStatus.PENDING


class VideoSponsorshipJobUpdate(BaseModel):
    status: JobStatus | None
    error_message: str | None = None


class VideoSponsorshipJobResponse(BaseModel):
    task_id: UUID
    created_at: PastDatetime
    updated_at: PastDatetime
    youtube_id: str
    status: JobStatus
    error_message: str | None
