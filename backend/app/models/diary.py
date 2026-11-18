from datetime import date, datetime
from typing import Optional, TYPE_CHECKING
from sqlalchemy import String, Integer, SmallInteger, Date, DateTime, Text, ForeignKey, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.media import Media


class WatchStatus(Base):
    __tablename__ = "watch_statuses"

    status_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    status_name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)

    diary_entries: Mapped[list["DiaryEntry"]] = relationship("DiaryEntry", back_populates="status")


class DiaryEntry(Base):
    __tablename__ = "diary_entries"

    entry_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    media_id: Mapped[int] = mapped_column(
        ForeignKey("media.media_id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )
    status_id: Mapped[int] = mapped_column(
        SmallInteger,
        ForeignKey("watch_statuses.status_id", ondelete="RESTRICT"),
        nullable=False
    )
    view_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_id", "media_id", "view_order", name="uq_user_media_view"),
    )

    # Связи
    user: Mapped["User"] = relationship("User", back_populates="diary_entries")
    media: Mapped["Media"] = relationship("Media", back_populates="diary_entries", lazy="joined")
    status: Mapped["WatchStatus"] = relationship("WatchStatus", back_populates="diary_entries", lazy="joined")
    review: Mapped[Optional["Review"]] = relationship(
        "Review",
        back_populates="entry",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="joined"
    )


class Review(Base):
    __tablename__ = "reviews"

    review_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("diary_entries.entry_id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    rating: Mapped[Optional[int]] = mapped_column(SmallInteger, nullable=True)
    review_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Связь
    entry: Mapped["DiaryEntry"] = relationship("DiaryEntry", back_populates="review")