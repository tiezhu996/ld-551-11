from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants.enums import QATopicStatus
from app.core.database import Base


class QATopic(Base):
    __tablename__ = "qa_topics"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[QATopicStatus] = mapped_column(Enum(QATopicStatus), default=QATopicStatus.NORMAL, nullable=False)
    reply_count: Mapped[int] = mapped_column(default=0, nullable=False)
    last_reply_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    course = relationship("Course", back_populates="qa_topics")
    user = relationship("User", back_populates="qa_topics")
    replies = relationship("QAReply", back_populates="topic", cascade="all, delete-orphan", order_by="QAReply.created_at")
    read_records = relationship("QAReadRecord", back_populates="topic", cascade="all, delete-orphan")


class QAReply(Base):
    __tablename__ = "qa_replies"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("qa_topics.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    topic = relationship("QATopic", back_populates="replies")
    user = relationship("User", back_populates="qa_replies")


class QAReadRecord(Base):
    __tablename__ = "qa_read_records"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    topic_id: Mapped[int] = mapped_column(ForeignKey("qa_topics.id", ondelete="CASCADE"), nullable=False)
    last_read_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    topic = relationship("QATopic", back_populates="read_records")
    user = relationship("User", back_populates="qa_read_records")
