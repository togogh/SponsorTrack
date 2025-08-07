from pydantic import BaseModel, HttpUrl, field_validator, model_validator, UUID4
from typing import Optional
from backend.core.constants import constants
from urllib.parse import urlparse
from .sponsorship import SponsorLinksValidatorMixin


class VideoSponsorshipParams(BaseModel):
    youtube_id: Optional[str] = None
    youtube_url: Optional[HttpUrl] = None
    video_uuid: Optional[UUID4] = None

    @field_validator("youtube_url")
    @classmethod
    def validate_youtube_url(cls, youtube_url: Optional[HttpUrl]) -> Optional[HttpUrl]:
        if not youtube_url:
            return None
        parse_result = urlparse(str(youtube_url))
        if parse_result.netloc not in constants.YOUTUBE_DOMAINS:
            raise ValueError("Url should be a valid Youtube url")
        return HttpUrl(youtube_url)

    @model_validator(mode="after")
    def ensure_url_or_id(self) -> "VideoSponsorshipParams":
        if not self.youtube_id and not self.youtube_url and not self.video_uuid:
            raise ValueError(
                "One of `youtube_id`, `youtube_url`, or `video_uuid` must be provided."
            )
        if (
            (self.youtube_id and self.youtube_url)
            or (self.youtube_id and self.video_uuid)
            or (self.youtube_url and self.video_uuid)
        ):
            raise ValueError(
                "Only one of `youtube_id`, `youtube_url`, or `video_uuid` should be provided."
            )
        return self


class VideoSponsorshipResponseSponsorships(SponsorLinksValidatorMixin, BaseModel):
    sponsorship_id: UUID4
    sponsor_name: str
    sponsor_description: str
    sponsor_links: list[str] | None = None
    sponsor_coupon_code: str | None = None
    sponsor_offer: str | None = None


class VideoSponsorshipResponseSegments(BaseModel):
    segment_id: UUID4
    segment_start_time: float
    segment_end_time: float
    segment_sponsorships: list[VideoSponsorshipResponseSponsorships]


class VideoSponsorshipResponse(BaseModel):
    youtube_id: str
    sponsored_segments: list[VideoSponsorshipResponseSegments]
