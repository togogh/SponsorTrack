from .main import celery_app
import asyncio


@celery_app.task(store_result=True)
def process_create_video_sponsorships(youtube_id: str):
    async def run_async_task():
        from backend.services.video_sponsorship.video_sponsorship import VideoSponsorshipService
        from backend.core.session import get_async_session  # Your async session

        service = VideoSponsorshipService.fresh_context()
        async with get_async_session() as session:
            return await service.create_video_sponsorships(youtube_id, session)

    return asyncio.run(run_async_task())

    # from backend.services.video_sponsorship.video_sponsorship import VideoSponsorshipService
    # from backend.core.session import get_sync_session

    # service = VideoSponsorshipService.fresh_context()
    # with get_sync_session() as session:
    #     return asyncio.run(service.create_video_sponsorships(youtube_id, session))
