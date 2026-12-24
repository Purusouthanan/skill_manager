"""Pydantic schemas for Module 4: Progress Tracking.

Owner: Praneesh
Strict separation from SQLAlchemy ORM models. All JSON fields use snake_case
per SYSTEM_ARCHITECTURE.md Section 5.6 and Section 7.
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CourseStatus(str, Enum):
    """Allowed course tracking statuses (BR-06)."""

    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class ProgressSkillRef(BaseModel):
    """Minimal skill representation attached to a tracked course."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: int
    skill_name: str


class ProgressUpdateRequest(BaseModel):
    """Request body for PUT /api/v1/learners/{learner_id}/progress/{course_id}."""

    status: CourseStatus
    progress_pct: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description=(
            "Individual course completion percentage (0-100). "
            "Auto-set to 0 for Not Started, 100 for Completed, "
            "and defaults to 50 for In Progress when omitted (BR-07)."
        ),
    )


class AssessmentUpsertRequest(BaseModel):
    """Request body for PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment."""

    score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Assessment score as an integer between 0 and 100 inclusive (BR-08).",
    )


class CourseProgressItemResponse(BaseModel):
    """Single tracked course progress record."""

    model_config = ConfigDict(from_attributes=True)

    progress_id: int
    learner_id: int
    course_id: int
    title: str
    description: Optional[str] = None
    difficulty_level: Optional[str] = None
    estimated_hours: Optional[float] = None
    mapped_skills: list[ProgressSkillRef] = Field(default_factory=list)
    status: CourseStatus
    progress_pct: int = Field(..., ge=0, le=100)
    assessment_score: Optional[int] = Field(default=None, ge=0, le=100)
    completed_at: Optional[datetime] = None
    updated_at: datetime


class ProgressListResponse(BaseModel):
    """Response for GET /api/v1/learners/{learner_id}/progress."""

    learner_id: int
    overall_completion_pct: float = Field(..., ge=0.0, le=100.0)
    completed_count: int = Field(..., ge=0)
    total_tracked_count: int = Field(..., ge=0)
    items: list[CourseProgressItemResponse] = Field(default_factory=list)


class AssessmentResponse(BaseModel):
    """Response for PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment."""

    model_config = ConfigDict(from_attributes=True)

    assessment_id: int
    progress_id: int
    course_id: int
    score: int = Field(..., ge=0, le=100)
    recorded_at: datetime
    updated_at: datetime
