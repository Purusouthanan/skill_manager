"""SQLAlchemy repository for Learner Profile Management (Owner: Sudharsan)."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.catalog import Course, CourseSkill, JobRole, Skill
from app.models.learner import Learner, LearnerSkill
from app.models.progress import Assessment, CourseProgress


class LearnerRepository:
    """Encapsulates all database operations for learners, skills, and completed courses."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, learner_id: int) -> Learner | None:
        """Fetch a learner by primary key with target role and skills eager-loaded."""
        stmt = (
            select(Learner)
            .options(
                joinedload(Learner.target_role),
                joinedload(Learner.learner_skills).joinedload(LearnerSkill.skill),
            )
            .where(Learner.learner_id == learner_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_by_email(self, email: str) -> Learner | None:
        """Fetch a learner by normalized email address."""
        stmt = select(Learner).where(Learner.email == email.strip().lower())
        return self.db.execute(stmt).scalar_one_or_none()

    def create(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        education_level: str | None = None,
        bio: str | None = None,
    ) -> Learner:
        """Persist a new learner record."""
        learner = Learner(
            full_name=full_name,
            email=email.strip().lower(),
            password_hash=password_hash,
            education_level=education_level,
            bio=bio,
        )
        self.db.add(learner)
        self.db.commit()
        self.db.refresh(learner)
        return learner

    def update_profile(
        self,
        learner: Learner,
        *,
        full_name: str,
        education_level: str | None,
        bio: str | None,
    ) -> Learner:
        """Update basic learner profile fields."""
        learner.full_name = full_name
        learner.education_level = education_level
        learner.bio = bio
        learner.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(learner)
        return learner

    def get_job_role(self, role_id: int) -> JobRole | None:
        """Fetch a canonical job role by ID."""
        return self.db.get(JobRole, role_id)

    def update_target_role(self, learner: Learner, role_id: int) -> Learner:
        """Set or replace the learner's single active target job role (BR-01)."""
        learner.target_role_id = role_id
        learner.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(learner)
        return learner

    def get_skill(self, skill_id: int) -> Skill | None:
        """Fetch a canonical skill by ID."""
        return self.db.get(Skill, skill_id)

    def get_learner_skill(self, learner_id: int, skill_id: int) -> LearnerSkill | None:
        """Fetch a specific learner-skill association if present."""
        stmt = (
            select(LearnerSkill)
            .options(joinedload(LearnerSkill.skill))
            .where(
                LearnerSkill.learner_id == learner_id,
                LearnerSkill.skill_id == skill_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def add_skill(
        self,
        learner_id: int,
        skill_id: int,
        acquired_source: str = "Manual",
        *,
        commit: bool = True,
    ) -> LearnerSkill:
        """Idempotently add a canonical skill to a learner without duplicates (BR-03, BR-09)."""
        existing = self.get_learner_skill(learner_id, skill_id)
        if existing is not None:
            return existing

        entry = LearnerSkill(
            learner_id=learner_id,
            skill_id=skill_id,
            acquired_source=acquired_source,
        )
        self.db.add(entry)
        if commit:
            self.db.commit()
            self.db.refresh(entry)
        else:
            self.db.flush()
        return entry

    def remove_skill(self, learner_skill: LearnerSkill) -> None:
        """Delete a learner-skill association (BR-10)."""
        self.db.delete(learner_skill)
        self.db.commit()

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        """Derive completed course IDs directly from course_progress (no duplicate table)."""
        stmt = (
            select(CourseProgress.course_id)
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.status == "Completed",
            )
            .order_by(CourseProgress.course_id)
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_course_with_skills(self, course_id: int) -> Course | None:
        """Fetch a course along with its mapped skills."""
        stmt = (
            select(Course)
            .options(joinedload(Course.course_skills).joinedload(CourseSkill.skill))
            .where(Course.course_id == course_id)
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_course_progress(self, learner_id: int, course_id: int) -> CourseProgress | None:
        """Fetch an existing course progress record for a learner and course."""
        stmt = (
            select(CourseProgress)
            .options(joinedload(CourseProgress.assessment))
            .where(
                CourseProgress.learner_id == learner_id,
                CourseProgress.course_id == course_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def record_completed_course(
        self,
        *,
        learner_id: int,
        course: Course,
        assessment_score: int,
    ) -> CourseProgress:
        """Record a course as Completed with passing score and sync mapped skills (BR-09)."""
        now = datetime.now(timezone.utc)
        progress = self.get_course_progress(learner_id, course.course_id)

        if progress is None:
            progress = CourseProgress(
                learner_id=learner_id,
                course_id=course.course_id,
                status="Completed",
                progress_pct=100,
                completed_at=now,
                updated_at=now,
            )
            self.db.add(progress)
            self.db.flush()
        else:
            progress.status = "Completed"
            progress.progress_pct = 100
            progress.completed_at = now
            progress.updated_at = now

        if progress.assessment is None:
            assessment = Assessment(
                progress_id=progress.progress_id,
                score=assessment_score,
                recorded_at=now,
                updated_at=now,
            )
            self.db.add(assessment)
        else:
            progress.assessment.score = assessment_score
            progress.assessment.updated_at = now

        for course_skill in course.course_skills:
            self.add_skill(
                learner_id,
                course_skill.skill_id,
                acquired_source="CourseCompletion",
                commit=False,
            )

        self.db.commit()
        self.db.refresh(progress)
        return progress
