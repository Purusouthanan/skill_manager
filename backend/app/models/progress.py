"""Progress and Assessment ORM entities (shared schema for completed-course derivation)."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CourseProgress(Base):
    """Tracks a learner's status and completion percentage for a course."""

    __tablename__ = "course_progress"
    __table_args__ = (
        UniqueConstraint("learner_id", "course_id", name="uq_learner_course_progress"),
        CheckConstraint(
            "status IN ('Not Started', 'In Progress', 'Completed')",
            name="ck_course_progress_status",
        ),
        CheckConstraint(
            "progress_pct >= 0 AND progress_pct <= 100",
            name="ck_course_progress_pct",
        ),
        Index("ix_course_progress_learner_status", "learner_id", "status"),
    )

    progress_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learners.learner_id", ondelete="CASCADE"), nullable=False
    )
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.course_id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Not Started")
    progress_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    assessment: Mapped["Assessment | None"] = relationship(
        "Assessment", back_populates="progress", uselist=False, cascade="all, delete-orphan"
    )


class Assessment(Base):
    """Stores the learner's recorded assessment score for a tracked course."""

    __tablename__ = "assessments"
    __table_args__ = (
        UniqueConstraint("progress_id", name="uq_assessment_progress"),
        CheckConstraint("score >= 0 AND score <= 100", name="ck_assessment_score"),
    )

    assessment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    progress_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("course_progress.progress_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    progress: Mapped["CourseProgress"] = relationship("CourseProgress", back_populates="assessment")
