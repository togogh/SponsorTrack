from fastapi import APIRouter, Depends, Query
from typing import Optional
from backend.schemas.all import (
    VideoSponsorshipParams,
    VideoSponsorshipResponse,
    VideoSponsorshipJobResponse,
)
from pydantic import HttpUrl, ValidationError, UUID4
from fastapi.exceptions import RequestValidationError
from backend.services.video_sponsorship.video_sponsorship import VideoSponsorshipService
from backend.core.session import session_dependency
from sqlalchemy.ext.asyncio import AsyncSession
from backend.logs.config import get_logger
from backend.repositories.all import (
    SponsoredSegmentRepository,
    VideoRepository,
    VideoMetadataRepository,
    GeneratedSponsorshipRepository,
    SponsorshipRepository,
    VideoSponsorshipJobRepository,
)

router = APIRouter()
logger = get_logger(__name__)


def get_video_sponsorship_service() -> VideoSponsorshipService:
    return VideoSponsorshipService(
        VideoRepository,
        SponsoredSegmentRepository,
        VideoMetadataRepository,
        SponsorshipRepository,
        GeneratedSponsorshipRepository,
        VideoSponsorshipJobRepository,
    )


def parse_video_sponsorship_request(
    youtube_id: Optional[str] = Query(None),
    youtube_url: Optional[HttpUrl] = Query(None),
    video_uuid: Optional[UUID4] = Query(None),
) -> VideoSponsorshipParams:
    try:
        return VideoSponsorshipParams(
            youtube_id=youtube_id, youtube_url=youtube_url, video_uuid=video_uuid
        )
    except ValidationError as e:
        logger.error(e)
        raise RequestValidationError(e.errors())


@router.get(
    "/videos/sponsorships/",
    response_model=VideoSponsorshipResponse | VideoSponsorshipJobResponse,
    status_code=200,
)
async def get_video_sponsorships(
    params: VideoSponsorshipParams = Depends(parse_video_sponsorship_request),
    service: VideoSponsorshipService = Depends(get_video_sponsorship_service),
    session: AsyncSession = Depends(session_dependency),
):
    try:
        return await service.fetch_video_sponsorships(params, session, is_create=False)
    except Exception as e:
        logger.error(e)
        raise e


@router.put(
    "/videos/sponsorships/",
    response_model=VideoSponsorshipResponse | VideoSponsorshipJobResponse,
    status_code=200,
)
async def put_video_sponsorships(
    params: VideoSponsorshipParams = Depends(parse_video_sponsorship_request),
    service: VideoSponsorshipService = Depends(get_video_sponsorship_service),
    session: AsyncSession = Depends(session_dependency),
):
    try:
        return await service.fetch_video_sponsorships(params, session, is_create=True)
    except Exception as e:
        logger.error(e)
        raise e
