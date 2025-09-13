from pydantic import HttpUrl
from urllib.parse import urlparse, parse_qs
from fastapi import HTTPException
from backend.repositories.all import VideoRepository
from backend.schemas.all import VideoCreate, VideoSponsorshipParams
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.all import Video
from backend.utils.http import get_requests_session
from typing import Tuple


async def extract_id_from_url(url: HttpUrl) -> str:
    # Extract video id from url
    parse_result = urlparse(str(url))
    try:
        if parse_result.path == "/watch":
            video_id = parse_qs(parse_result.query)["v"][0]
        elif parse_result.netloc == "youtu.be":
            video_id = parse_result.path.split("/")[1]
        elif parse_result.path.startswith("/embed/"):
            video_id = parse_result.path.split("/embed/")[1]
        elif parse_result.path.startswith("/shorts/"):
            video_id = parse_result.path.split("/shorts/")[1]
    except Exception:
        raise HTTPException(status_code=400, detail="Input url doesn't contain a valid video id")

    try:
        if len(video_id) > 0:
            return video_id
        else:
            raise Exception
    except Exception:
        raise HTTPException(status_code=400, detail="Input url doesn't contain a valid video id")


async def ensure_video_exists_on_youtube(youtube_id: str) -> str:
    # Check if video id belongs to an actual youtube video
    s = get_requests_session()
    url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={youtube_id}&format=json"
    response = s.get(url)
    if response.status_code != 200:
        raise HTTPException(status_code=404, detail="Video id doesn't exist on Youtube")
    return youtube_id


async def create_video(
    youtube_id: str, video_repo: VideoRepository, session: AsyncSession
) -> Video:
    video_create_data = VideoCreate(youtube_id=youtube_id)
    video = await video_repo.add(video_create_data, session)
    return video


async def get_video_and_youtube_id(
    params: VideoSponsorshipParams, video_repo: VideoRepository, session: AsyncSession
) -> Tuple[Video, str]:
    if params.video_uuid:
        video = await video_repo.get_by_id(params.video_uuid, session)
        if video:
            youtube_id = video.youtube_id
        else:
            youtube_id = None
    else:
        if params.youtube_id:
            youtube_id = params.youtube_id
        else:
            youtube_id = await extract_id_from_url(params.youtube_url)
        youtube_id = await ensure_video_exists_on_youtube(youtube_id)
        video = await video_repo.get_by_youtube_id(youtube_id, session)
    return video, youtube_id
