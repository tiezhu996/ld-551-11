from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.constants.enums import QATopicStatus
from app.core.database import get_db
from app.models.user import User
from app.schemas.common import PageResponse
from app.schemas.qa import QATopicCreate, QATopicDetailResponse, QATopicPinUpdate, QATopicResponse, QAReplyCreate, QAReplyResponse, QAUnreadCountResponse
from app.services.qa_service import QAService

router = APIRouter(prefix="/courses/{course_id}/qa", tags=["qa"])


@router.get("/topics", response_model=PageResponse[QATopicResponse])
def list_topics(
    course_id: int,
    page: int = 1,
    size: int = 20,
    user: User | None = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total, items = QAService.list_topics(db, course_id, user=user, page=page, size=size)
    return PageResponse(total=total, page=page, size=size, items=items)


@router.get("/topics/{topic_id}", response_model=QATopicDetailResponse)
def get_topic(
    course_id: int,
    topic_id: int,
    db: Session = Depends(get_db),
):
    return QAService.get_topic(db, topic_id)


@router.post("/topics", response_model=QATopicResponse)
def create_topic(
    course_id: int,
    payload: QATopicCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return QAService.create_topic(db, user, course_id, payload)


@router.post("/topics/{topic_id}/replies", response_model=QAReplyResponse)
def create_reply(
    course_id: int,
    topic_id: int,
    payload: QAReplyCreate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return QAService.create_reply(db, user, topic_id, payload)


@router.patch("/topics/{topic_id}/pin", response_model=QATopicResponse)
def pin_topic(
    course_id: int,
    topic_id: int,
    payload: QATopicPinUpdate,
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return QAService.pin_topic(db, user, topic_id, payload.status)


@router.get("/unread", response_model=QAUnreadCountResponse)
def get_unread_count(
    course_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = QAService.get_unread_count(db, user, course_id)
    return QAUnreadCountResponse(course_id=course_id, unread_count=count)


@router.post("/topics/{topic_id}/read")
def mark_as_read(
    course_id: int,
    topic_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    QAService.mark_as_read(db, user, topic_id)
    return {"code": 0, "message": "success"}
