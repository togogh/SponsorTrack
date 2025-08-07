from sqlalchemy import Column, UUID, Enum, String
from backend.models.base import Base
import enum


class JobStatus(enum.Enum):
    FAILURE = "FAILURE"
    PENDING = "PENDING"
    RECEIVED = "RECEIVED"
    RETRY = "RETRY"
    REVOKED = "REVOKED"
    STARTED = "STARTED"
    SUCCESS = "SUCCESS"


class VideoSponsorshipJob(Base):
    youtube_id = Column(String, nullable=False, index=True, unique=True)
    task_id = Column(UUID, nullable=False, unique=True)
    status = Column(Enum(JobStatus, inherit_schema=True), nullable=False, index=True)
    error_message = Column(String)
