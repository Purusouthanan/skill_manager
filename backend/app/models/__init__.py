"""Export all SQLAlchemy ORM models so Base.metadata registers every table."""

from app.models.catalog import Course, CourseSkill, JobRole, RoleSkill, Skill
from app.models.learner import Learner, LearnerSkill
from app.models.progress import Assessment, CourseProgress

__all__ = [
    "Skill",
    "JobRole",
    "RoleSkill",
    "Course",
    "CourseSkill",
    "Learner",
    "LearnerSkill",
    "CourseProgress",
    "Assessment",
]
