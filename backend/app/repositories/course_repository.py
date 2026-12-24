"""SQLAlchemy repository for Course catalog lookups (Owner: Sowmiya)."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.catalog import Course, CourseSkill


class CourseRepository:
    """Encapsulates read-only database queries for courses and their mapped skills."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_courses_by_skill_ids(
        self,
        skill_ids: list[int],
        *,
        difficulty_level: str | None = None,
        exclude_course_ids: list[int] | None = None,
    ) -> list[Course]:
        """Fetch distinct courses mapped to at least one skill in skill_ids.

        Eagerly loads all mapped CourseSkill and Skill entries so callers avoid
        N+1 queries and lazy-load failures.
        """
        if not skill_ids:
            return []

        stmt = (
            select(Course)
            .join(Course.course_skills)
            .options(joinedload(Course.course_skills).joinedload(CourseSkill.skill))
            .where(CourseSkill.skill_id.in_(skill_ids))
        )

        if difficulty_level is not None:
            stmt = stmt.where(Course.difficulty_level == difficulty_level)

        if exclude_course_ids:
            stmt = stmt.where(Course.course_id.notin_(exclude_course_ids))

        stmt = stmt.order_by(Course.course_id)
        return list(self.db.execute(stmt).unique().scalars().all())

