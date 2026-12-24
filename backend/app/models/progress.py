"""SQLAlchemy ORM models for Module 4: Progress Tracking.

Owner: Praneesh
Tables:
    - course_progress (CourseProgress)
    - assessments (Assessment)

Reuses the shared declarative ``Base`` from ``app.core.database`` owned by
Purusouth. Foreign keys reference ``learners.learner_id`` (Sudharsan) and
``courses.course_id`` (Purusouth/Sowmiya).
"""

from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CourseProgress(Base):
    """Tracks a learner's status and completion percentage for a course."""

    __tablename__ = "course_progress"

    progress_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("learners.learner_id", ondelete="CASCADE"),
        nullable=False,
    )
    course_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("courses.course_id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Not Started",
        server_default="Not Started",
    )
    progress_pct: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    assessment: Mapped["Assessment | None"] = relationship(
        "Assessment",
        back_populates="course_progress",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint("learner_id", "course_id", name="uq_learner_course_progress"),
        CheckConstraint(
            "status IN ('Not Started', 'In Progress', 'Completed')",
            name="ck_course_progress_status",
        ),
        CheckConstraint(
            "progress_pct >= 0 AND progress_pct <= 100",
            name="ck_course_progress_pct_range",
        ),
        Index("ix_course_progress_learner_status", "learner_id", "status"),
    )


class Assessment(Base):
    """Stores the learner's active assessment score for a tracked course."""

    __tablename__ = "assessments"

    assessment_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    progress_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("course_progress.progress_id", ondelete="CASCADE"),
        nullable=False,
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        onupdate=_utc_now,
    )

    course_progress: Mapped[CourseProgress] = relationship(
        "CourseProgress",
        back_populates="assessment",
    )

    __table_args__ = (
        UniqueConstraint("progress_id", name="uq_assessment_progress"),
        CheckConstraint("score >= 0 AND score <= 100", name="ck_assessment_score_range"),
    )
