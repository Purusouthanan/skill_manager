"""Pydantic schemas for Module 4: Progress Tracking (Owner: Praneesh)."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class CourseStatus(str, Enum):
    """Allowed course progress statuses matching the database CHECK constraint (BR-06)."""

    NOT_STARTED = "Not Started"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"


class ProgressUpdateRequest(BaseModel):
    """Request payload for PUT /api/v1/learners/{learner_id}/progress/{course_id}."""

    status: CourseStatus
    progress_pct: int | None = Field(default=None, ge=0, le=100)


class AssessmentUpdateRequest(BaseModel):
    """Request payload for PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment."""

    score: int = Field(ge=0, le=100)


class CourseProgressItem(BaseModel):
    """Single tracked course progress record returned in list and update responses."""

    model_config = ConfigDict(from_attributes=True)

    progress_id: int
    learner_id: int
    course_id: int
    title: str
    status: CourseStatus
    progress_pct: int
    assessment_score: int | None = None
    completed_at: datetime | None = None
    updated_at: datetime


class ProgressListResponse(BaseModel):
    """Response payload for GET /api/v1/learners/{learner_id}/progress."""

    learner_id: int
    overall_completion_pct: float
    items: list[CourseProgressItem] = Field(default_factory=list)


class AssessmentResponse(BaseModel):
    """Response payload for PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment."""

    model_config = ConfigDict(from_attributes=True)

    assessment_id: int
    progress_id: int
    course_id: int
    score: int
    recorded_at: datetime
    updated_at: datetime
