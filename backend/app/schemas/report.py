"""Pydantic schemas for Module 5: Reports (Owner: Praneesh)."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.learner import LearnerSkillItem
from app.schemas.progress import CourseProgressItem
from app.schemas.recommendation import RecommendedCourseItem
from app.schemas.skill_gap import GapSkill


class ReportLearnerInfo(BaseModel):
    """Learner identity details included in the consolidated report."""

    learner_id: int
    full_name: str
    email: str
    education_level: str | None = None
    bio: str | None = None


class ReportTargetRole(BaseModel):
    """Active target career role summary in the report."""

    role_id: int
    role_name: str


class ReportSkillSummary(BaseModel):
    """Aggregated skill profile and gap breakdown."""

    total_required_count: int = 0
    matched_count: int = 0
    missing_count: int = 0
    skill_coverage_pct: float = 0.0
    current_skills: list[LearnerSkillItem] = Field(default_factory=list)
    matched_skills: list[GapSkill] = Field(default_factory=list)
    missing_skills: list[GapSkill] = Field(default_factory=list)
    extra_skills: list[GapSkill] = Field(default_factory=list)


class ReportLearningProgress(BaseModel):
    """Aggregated course progress summary in the report."""

    overall_completion_pct: float = 0.0
    tracked_courses: list[CourseProgressItem] = Field(default_factory=list)


class ReportResponse(BaseModel):
    """Response payload for GET /api/v1/learners/{learner_id}/report."""

    generated_at: datetime
    learner: ReportLearnerInfo
    target_role: ReportTargetRole | None = None
    skill_summary: ReportSkillSummary
    recommended_courses: list[RecommendedCourseItem] = Field(default_factory=list)
    learning_progress: ReportLearningProgress
