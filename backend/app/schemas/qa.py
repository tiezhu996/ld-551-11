from datetime import datetime

from pydantic import BaseModel

from app.constants.enums import QATopicStatus
from app.schemas.user import UserResponse


class QATopicCreate(BaseModel):
    title: str
    content: str


class QAReplyCreate(BaseModel):
    content: str


class QATopicPinUpdate(BaseModel):
    status: QATopicStatus


class QAReplyResponse(BaseModel):
    id: int
    topic_id: int
    user_id: int
    content: str
    created_at: datetime
    user: UserResponse | None = None

    model_config = {"from_attributes": True}


class QATopicResponse(BaseModel):
    id: int
    course_id: int
    user_id: int
    title: str
    content: str
    status: QATopicStatus
    reply_count: int
    last_reply_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    user: UserResponse | None = None
    is_unread: bool = False

    model_config = {"from_attributes": True}


class QATopicDetailResponse(QATopicResponse):
    replies: list[QAReplyResponse] = []


class QAUnreadCountResponse(BaseModel):
    course_id: int
    unread_count: int
