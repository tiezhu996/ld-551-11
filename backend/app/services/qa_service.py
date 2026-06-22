from datetime import UTC, datetime

from sqlalchemy import case, desc
from sqlalchemy.orm import Session, joinedload

from app.constants.enums import QATopicStatus, UserRole
from app.exceptions.course import CourseNotFoundException, CoursePermissionException
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.qa import QAReadRecord, QAReply, QATopic
from app.models.user import User
from app.schemas.qa import QATopicCreate, QAReplyCreate


class QAService:
    @staticmethod
    def _check_enrolled(db: Session, user: User, course_id: int) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.role == UserRole.INSTRUCTOR:
            course = db.get(Course, course_id)
            if course and course.instructor_id == user.id:
                return
            raise CoursePermissionException("非该课程讲师，无权操作")
        enrolled = db.query(Enrollment).filter_by(user_id=user.id, course_id=course_id).first()
        if not enrolled:
            raise CoursePermissionException("未购买该课程，无法提问或回复")

    @staticmethod
    def _check_instructor(db: Session, user: User, course_id: int) -> None:
        if user.role == UserRole.ADMIN:
            return
        if user.role == UserRole.INSTRUCTOR:
            course = db.get(Course, course_id)
            if course and course.instructor_id == user.id:
                return
        raise CoursePermissionException("仅课程讲师或管理员可置顶")

    @staticmethod
    def list_topics(
        db: Session,
        course_id: int,
        user: User | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[int, list[QATopic]]:
        query = (
            db.query(QATopic)
            .options(joinedload(QATopic.user))
            .filter(QATopic.course_id == course_id)
        )
        query = query.order_by(
            desc(case((QATopic.status == QATopicStatus.PINNED, 1), else_=0)),
            desc(QATopic.last_reply_at),
            desc(QATopic.created_at),
        )
        total = query.count()
        topics = query.offset((page - 1) * size).limit(size).all()
        if user:
            for topic in topics:
                read_record = db.query(QAReadRecord).filter_by(user_id=user.id, topic_id=topic.id).first()
                if not read_record:
                    topic.is_unread = topic.reply_count > 0
                elif topic.last_reply_at and topic.last_reply_at > read_record.last_read_at:
                    topic.is_unread = True
                else:
                    topic.is_unread = False
        return total, topics

    @staticmethod
    def get_topic(db: Session, topic_id: int) -> QATopic:
        topic = (
            db.query(QATopic)
            .options(joinedload(QATopic.user), joinedload(QATopic.replies).joinedload(QAReply.user))
            .filter(QATopic.id == topic_id)
            .first()
        )
        if not topic:
            raise CourseNotFoundException("问题不存在")
        return topic

    @staticmethod
    def create_topic(db: Session, user: User, course_id: int, payload: QATopicCreate) -> QATopic:
        QAService._check_enrolled(db, user, course_id)
        course = db.get(Course, course_id)
        if not course:
            raise CourseNotFoundException()
        topic = QATopic(course_id=course_id, user_id=user.id, title=payload.title, content=payload.content)
        db.add(topic)
        db.flush()
        read_record = QAReadRecord(user_id=user.id, topic_id=topic.id)
        db.add(read_record)
        db.commit()
        db.refresh(topic)
        return topic

    @staticmethod
    def create_reply(db: Session, user: User, topic_id: int, payload: QAReplyCreate) -> QAReply:
        topic = db.get(QATopic, topic_id)
        if not topic:
            raise CourseNotFoundException("问题不存在")
        QAService._check_enrolled(db, user, topic.course_id)
        reply = QAReply(topic_id=topic_id, user_id=user.id, content=payload.content)
        db.add(reply)
        topic.reply_count += 1
        topic.last_reply_at = datetime.now(UTC)
        db.flush()
        db.commit()
        db.refresh(reply)
        return reply

    @staticmethod
    def pin_topic(db: Session, user: User, topic_id: int, status: QATopicStatus) -> QATopic:
        topic = db.get(QATopic, topic_id)
        if not topic:
            raise CourseNotFoundException("问题不存在")
        QAService._check_instructor(db, user, topic.course_id)
        topic.status = status
        db.commit()
        db.refresh(topic)
        return topic

    @staticmethod
    def get_unread_count(db: Session, user: User, course_id: int) -> int:
        topics = db.query(QATopic).filter(QATopic.course_id == course_id).all()
        unread = 0
        for topic in topics:
            if topic.reply_count == 0:
                continue
            read_record = db.query(QAReadRecord).filter_by(user_id=user.id, topic_id=topic.id).first()
            if not read_record:
                unread += 1
            elif topic.last_reply_at and topic.last_reply_at > read_record.last_read_at:
                unread += 1
        return unread

    @staticmethod
    def mark_as_read(db: Session, user: User, topic_id: int) -> None:
        topic = db.get(QATopic, topic_id)
        if not topic:
            raise CourseNotFoundException("问题不存在")
        read_record = db.query(QAReadRecord).filter_by(user_id=user.id, topic_id=topic_id).first()
        now = datetime.now(UTC)
        if read_record:
            read_record.last_read_at = now
        else:
            read_record = QAReadRecord(user_id=user.id, topic_id=topic_id, last_read_at=now)
            db.add(read_record)
        db.commit()
