from backend.services.video_sponsorship.video import (
    extract_id_from_url,
    create_video,
    ensure_video_exists_on_youtube,
    get_video_and_youtube_id,
)
import pytest
from fastapi.exceptions import HTTPException
from backend.repositories.all import VideoRepository
from backend.models.all import Video
from backend.schemas.all import VideoSponsorshipParams
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError


@pytest.fixture
def repo():
    return VideoRepository()


@pytest.mark.parametrize(
    "youtube_id, expected_error",
    [
        pytest.param("7a_wOgXrHn8", None),
        pytest.param("invalid_id", ValueError),
    ],
)
async def test_ensure_video_exists_on_youtube(youtube_id, expected_error):
    if expected_error is not None:
        with pytest.raises(expected_error):
            await ensure_video_exists_on_youtube(youtube_id=youtube_id)
    else:
        extracted_youtube_id = await ensure_video_exists_on_youtube(youtube_id=youtube_id)
        assert extracted_youtube_id == youtube_id


@pytest.mark.parametrize(
    "input, output, error",
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ", None),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ", None),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s", "dQw4w9WgXcQ", None),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ", None),
        ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ", None),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&feature=youtu.be", "dQw4w9WgXcQ", None),
        ("https://www.youtube.com/watch?v=", "", HTTPException),
        ("https://www.youtube.com/watch?vid=dQw4w9WgXcQ", "", HTTPException),
        ("https://www.youtube.com/watch", "", HTTPException),
        ("https://www.youtube.com/embed/", "", HTTPException),
        ("https://youtu.be/", "", HTTPException),
        ("https://m.youtube.com/watch", "", HTTPException),
        ("https://m.youtube.com/watch?v=", "", HTTPException),
        (
            "https://www.youtube.com/playlist?list=PL9tY0BWXOZFtcyH4T7pXfKHLGxN1h0DHz",
            "",
            HTTPException,
        ),
        ("https://www.youtube.com/channel/UC-9-kyTW8ZkZNDHQJ6FgpwQ", "", HTTPException),
        ("https://www.youtube.com/user/PewDiePie", "", HTTPException),
    ],
)
async def test_extract_id_from_url(input, output, error):
    if error is not None:
        with pytest.raises(error):
            await extract_id_from_url(input)
    else:
        id = await extract_id_from_url(input)
        assert id == output


@pytest.mark.parametrize(
    "youtube_id, error",
    [
        ("YDX1-5T_uQ4", None),
        ("YDX1-5T_uQ4", IntegrityError),
        ("A1b2C3d4E5F", ValidationError),
        ("", ValidationError),
        (None, ValidationError),
    ],
)
@pytest.mark.asyncio(loop_scope="session")
async def test_create_video(youtube_id, error, repo, test_session):
    if error is not None:
        with pytest.raises(error):
            try:
                await create_video(youtube_id, repo, test_session)
            finally:
                await test_session.rollback()
    else:
        video = await create_video(youtube_id, repo, test_session)
        assert isinstance(video, Video)
        assert video.youtube_id == youtube_id


@pytest.mark.asyncio(loop_scope="session")
async def test_get_video_and_youtube_id(repo, test_session):
    youtube_id = "ywJtKTRhq5A"

    returned_video, returned_youtube_id = await get_video_and_youtube_id(
        VideoSponsorshipParams(youtube_id=youtube_id), repo, test_session
    )
    assert not returned_video
    assert returned_youtube_id == youtube_id

    returned_video, returned_youtube_id = await get_video_and_youtube_id(
        VideoSponsorshipParams(youtube_url=f"https://www.youtube.com/watch?v={youtube_id}"),
        repo,
        test_session,
    )
    assert not returned_video
    assert returned_youtube_id == youtube_id

    returned_video, returned_youtube_id = await get_video_and_youtube_id(
        VideoSponsorshipParams(video_id="3eb8a4b9-0b20-45f1-8bcb-f03870e1db2a"), repo, test_session
    )
    assert not returned_video
    assert not returned_youtube_id
