"""SQLAlchemy repository for Progress Tracking & Assessments (Owner: Praneesh)."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.catalog import Course, CourseSkill, RoleSkill
from app.models.learner import Learner, LearnerSkill
from app.models.progress import Assessment, CourseProgress


class ProgressRepository:
    """Encapsulates all database queries and persistence for course progress and assessments."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_learner(self, learner_id: int) -> Learner | None:
        """Fetch a learner by ID with skills eager-loaded."""
        stmt = (
            select(Learner)
            .options(joinedload(Learner.learner_skills))
            .where(Learner.learner_id == learner_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        """Return course_id values where the learner's status is 'Completed'.

        Matches the CompletedCoursesProvider protocol consumed by RecommendationService.
        """
        stmt = (
            select(CourseProgress.course_id)
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.status == "Completed",
            )
            .order_by(CourseProgress.course_id)
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_progress_records(self, learner_id: int) -> list[tuple[CourseProgress, Course]]:
        """Return all tracked CourseProgress rows paired with their Course entity."""
        stmt = (
            select(CourseProgress, Course)
            .join(Course, Course.course_id == CourseProgress.course_id)
            .options(joinedload(CourseProgress.assessment))
            .where(CourseProgress.learner_id == learner_id)
            .order_by(CourseProgress.course_id)
        )
        return list(self.db.execute(stmt).unique().all())

    def get_progress_record(self, learner_id: int, course_id: int) -> CourseProgress | None:
        """Fetch a single learner-course progress record with assessment eager-loaded."""
        stmt = (
            select(CourseProgress)
            .options(joinedload(CourseProgress.assessment))
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.course_id == course_id,
            )
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_course_with_skills(self, course_id: int) -> Course | None:
        """Fetch a course along with its mapped CourseSkill rows."""
        stmt = (
            select(Course)
            .options(joinedload(Course.course_skills).joinedload(CourseSkill.skill))
            .where(Course.course_id == course_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_required_skill_ids_for_role(self, role_id: int) -> set[int]:
        """Return the set of canonical skill IDs required by a job role."""
        stmt = select(RoleSkill.skill_id).where(RoleSkill.role_id == role_id)
        return set(self.db.execute(stmt).scalars().all())

    def get_course_ids_by_skill_ids(self, skill_ids: set[int]) -> set[int]:
        """Return distinct course IDs mapped to at least one skill in skill_ids."""
        if not skill_ids:
            return set()
        stmt = (
            select(CourseSkill.course_id)
            .where(CourseSkill.skill_id.in_(skill_ids))
            .distinct()
        )
        return set(self.db.execute(stmt).scalars().all())

    def get_existing_learner_skill_ids(self, learner_id: int) -> set[int]:
        """Return the set of skill IDs currently attached to the learner."""
        stmt = select(LearnerSkill.skill_id).where(LearnerSkill.learner_id == learner_id)
        return set(self.db.execute(stmt).scalars().all())

    def create_progress(
        self,
        *,
        learner_id: int,
        course_id: int,
        status: str,
        progress_pct: int,
        completed_at: datetime | None = None,
        now: datetime | None = None,
        commit: bool = True,
    ) -> CourseProgress:
        """Create and persist a new CourseProgress record."""
        ts = now or datetime.now(timezone.utc)
        record = CourseProgress(
            learner_id=learner_id,
            course_id=course_id,
            status=status,
            progress_pct=progress_pct,
            completed_at=completed_at,
            updated_at=ts,
        )
        self.db.add(record)
        if commit:
            self.db.commit()
            self.db.refresh(record)
        else:
            self.db.flush()
        return record

    def update_progress(
        self,
        record: CourseProgress,
        *,
        status: str,
        progress_pct: int,
        completed_at: datetime | None,
        now: datetime | None = None,
        commit: bool = True,
    ) -> CourseProgress:
        """Update an existing CourseProgress record."""
        ts = now or datetime.now(timezone.utc)
        record.status = status
        record.progress_pct = progress_pct
        record.completed_at = completed_at
        record.updated_at = ts
        if commit:
            self.db.commit()
            self.db.refresh(record)
        else:
            self.db.flush()
        return record

    def upsert_assessment(
        self,
        progress: CourseProgress,
        *,
        score: int,
        now: datetime | None = None,
        commit: bool = True,
    ) -> Assessment:
        """Insert or update the single active assessment score for a progress record."""
        ts = now or datetime.now(timezone.utc)
        if progress.assessment is None:
            assessment = Assessment(
                progress_id=progress.progress_id,
                score=score,
                recorded_at=ts,
                updated_at=ts,
            )
            self.db.add(assessment)
        else:
            assessment = progress.assessment
            assessment.score = score
            assessment.updated_at = ts

        if commit:
            self.db.commit()
            self.db.refresh(assessment)
        else:
            self.db.flush()
        return assessment

    def sync_course_skills(
        self,
        learner_id: int,
        course: Course,
        *,
        commit: bool = False,
    ) -> None:
        """Add mapped course skills to learner_skills with acquired_source='CourseCompletion'.

        Prevents duplicate rows by checking existing learner skills first.
        """
        existing_skill_ids = self.get_existing_learner_skill_ids(learner_id)
        for course_skill in course.course_skills:
            if course_skill.skill_id in existing_skill_ids:
                continue
            self.db.add(
                LearnerSkill(
                    learner_id=learner_id,
                    skill_id=course_skill.skill_id,
                    acquired_source="CourseCompletion",
                )
            )
            existing_skill_ids.add(course_skill.skill_id)

        if commit:
            self.db.commit()
        else:
            self.db.flush()

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def refresh(self, instance: object) -> None:
        self.db.refresh(instance)
