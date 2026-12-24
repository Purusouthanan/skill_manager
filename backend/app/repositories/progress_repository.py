"""SQLAlchemy repository for Module 4: Progress Tracking.

Owner: Praneesh
Contains database queries ONLY. Zero business rules or HTTP logic.
Exposes ``get_completed_course_ids(learner_id)`` per IMPLEMENTATION_PLAN.md
Section 3.2 for consumption by Module 3 (Learning Recommendation).
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.progress import Assessment, CourseProgress


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProgressRepository:
    """Encapsulates all persistence operations for CourseProgress and Assessment."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, progress_id: int) -> Optional[CourseProgress]:
        """Fetch a single CourseProgress record by primary key."""
        stmt = (
            select(CourseProgress)
            .options(joinedload(CourseProgress.assessment))
            .where(CourseProgress.progress_id == progress_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_learner_and_course(
        self,
        learner_id: int,
        course_id: int,
    ) -> Optional[CourseProgress]:
        """Fetch the unique progress row for a (learner_id, course_id) pair."""
        stmt = (
            select(CourseProgress)
            .options(joinedload(CourseProgress.assessment))
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.course_id == course_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_by_learner(self, learner_id: int) -> list[CourseProgress]:
        """Return all tracked CourseProgress rows for a learner, ordered by updated_at desc."""
        stmt = (
            select(CourseProgress)
            .options(joinedload(CourseProgress.assessment))
            .where(CourseProgress.learner_id == learner_id)
            .order_by(CourseProgress.updated_at.desc(), CourseProgress.progress_id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        """Return course_id values where status == 'Completed' for the learner.

        Contract guaranteed to Sowmiya's RecommendationService (BR-11).
        """
        stmt = (
            select(CourseProgress.course_id)
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.status == "Completed",
            )
            .order_by(CourseProgress.course_id.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def create_progress(
        self,
        learner_id: int,
        course_id: int,
        status: str = "Not Started",
        progress_pct: int = 0,
        completed_at: Optional[datetime] = None,
    ) -> CourseProgress:
        """Insert a new CourseProgress record (caller controls commit/flush)."""
        now = _utc_now()
        record = CourseProgress(
            learner_id=learner_id,
            course_id=course_id,
            status=status,
            progress_pct=progress_pct,
            completed_at=completed_at,
            updated_at=now,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def update_progress(
        self,
        record: CourseProgress,
        status: str,
        progress_pct: int,
        completed_at: Optional[datetime],
    ) -> CourseProgress:
        """Update fields on an existing CourseProgress record (caller controls commit)."""
        record.status = status
        record.progress_pct = progress_pct
        record.completed_at = completed_at
        record.updated_at = _utc_now()
        self.db.flush()
        return record

    def get_assessment_by_progress_id(self, progress_id: int) -> Optional[Assessment]:
        """Fetch the active Assessment record linked to a progress row."""
        stmt = select(Assessment).where(Assessment.progress_id == progress_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def upsert_assessment(self, progress_id: int, score: int) -> Assessment:
        """Create or update the single active assessment score for a tracked course."""
        now = _utc_now()
        assessment = self.get_assessment_by_progress_id(progress_id)
        if assessment is None:
            assessment = Assessment(
                progress_id=progress_id,
                score=score,
                recorded_at=now,
                updated_at=now,
            )
            self.db.add(assessment)
        else:
            assessment.score = score
            assessment.updated_at = now
        self.db.flush()
        return assessment

    def commit(self) -> None:
        """Commit the current database transaction."""
        self.db.commit()

    def rollback(self) -> None:
        """Roll back the current database transaction."""
        self.db.rollback()

    def refresh(self, instance: object) -> None:
        """Refresh an ORM instance from the database."""
        self.db.refresh(instance)
