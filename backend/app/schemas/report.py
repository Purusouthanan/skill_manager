"""Pydantic schemas for Module 5: Reports.

Owner: Praneesh
Matches SYSTEM_ARCHITECTURE.md Section 5.7 contract strictly.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.progress import CourseProgressItemResponse


class ReportLearnerInfo(BaseModel):
    """Basic learner identity shown in the consolidated report."""

    learner_id: int
    full_name: str
    email: str
    education_level: Optional[str] = None


class ReportTargetRole(BaseModel):
    """Active target career role summary."""

    role_id: int
    role_name: str


class ReportSkillItem(BaseModel):
    """Skill entry included in report skill sections."""

    skill_id: int
    skill_name: str
    acquired_source: Optional[str] = None


class ReportSkillSummary(BaseModel):
    """Aggregated skill gap metrics sourced directly from Modules 1 & 2."""

    skill_coverage_pct: float = Field(..., ge=0.0, le=100.0)
    total_required_count: int = Field(default=0, ge=0)
    matched_count: int = Field(default=0, ge=0)
    missing_count: int = Field(default=0, ge=0)
    current_skills: list[ReportSkillItem] = Field(default_factory=list)
    matched_skills: list[ReportSkillItem] = Field(default_factory=list)
    missing_skills: list[ReportSkillItem] = Field(default_factory=list)
    extra_skills: list[ReportSkillItem] = Field(default_factory=list)


class ReportRecommendedCourse(BaseModel):
    """Recommended course entry sourced directly from Module 3."""

    course_id: int
    title: str
    description: str
    difficulty_level: str
    estimated_hours: float
    matched_missing_skills: list[ReportSkillItem] = Field(default_factory=list)


class ReportLearningProgress(BaseModel):
    """Learning progress summary sourced directly from Module 4."""

    overall_completion_pct: float = Field(..., ge=0.0, le=100.0)
    completed_count: int = Field(default=0, ge=0)
    total_tracked_count: int = Field(default=0, ge=0)
    tracked_courses: list[CourseProgressItemResponse] = Field(default_factory=list)


class LearnerReportResponse(BaseModel):
    """Consolidated read-only report for GET /api/v1/learners/{learner_id}/report."""

    generated_at: datetime
    learner: ReportLearnerInfo
    target_role: Optional[ReportTargetRole] = None
    skill_summary: ReportSkillSummary
    recommended_courses: list[ReportRecommendedCourse] = Field(default_factory=list)
    learning_progress: ReportLearningProgress
