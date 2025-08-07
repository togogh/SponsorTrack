from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from backend.models.all import VideoSponsorshipJob
from backend.schemas.video_sponsorship_job import (
    VideoSponsorshipJobCreate,
    VideoSponsorshipJobUpdate,
)
from pydantic import UUID4


class VideoSponsorshipJobRepository:
    async def get_by_id(self, id: UUID4, session: AsyncSession):
        stmt = select(VideoSponsorshipJob).where(VideoSponsorshipJob.id == id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_task_id(self, task_id: UUID4, session: AsyncSession):
        stmt = select(VideoSponsorshipJob).where(VideoSponsorshipJob.task_id == task_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_youtube_id(self, youtube_id: str, session: AsyncSession):
        stmt = select(VideoSponsorshipJob).where(VideoSponsorshipJob.youtube_id == youtube_id)
        result = await session.execute(stmt)
        return result.scalar_one_or_none()

    async def add(self, data: VideoSponsorshipJobCreate, session: AsyncSession):
        video_metadata = VideoSponsorshipJob(**data.model_dump())
        session.add(video_metadata)
        await session.commit()
        await session.refresh(video_metadata)
        return video_metadata

    async def update(self, id: UUID4, data: VideoSponsorshipJobUpdate, session: AsyncSession):
        values = data.model_dump(exclude_unset=True)
        if not values:
            return
        await session.execute(
            update(VideoSponsorshipJob)
            .where(VideoSponsorshipJob.id == id)
            .values(**values)
            .execution_options(synchronize_session="fetch")
        )
        await session.commit()
