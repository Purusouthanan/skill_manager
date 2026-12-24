"""Pydantic request and response schemas for Learner Profile Management (Owner: Sudharsan)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LearnerSkillItem(BaseModel):
    """Canonical skill entry attached to a learner profile."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: int
    skill_name: str
    category: str | None = None
    acquired_source: str


class LearnerProfileResponse(BaseModel):
    """Complete learner profile summary returned by GET/PUT /learners/{learner_id}."""

    learner_id: int
    full_name: str
    email: str
    education_level: str | None = None
    bio: str | None = None
    target_role_id: int | None = None
    target_role_name: str | None = None
    current_skills: list[LearnerSkillItem] = Field(default_factory=list)
    completed_course_ids: list[int] = Field(default_factory=list)


class LearnerUpdateRequest(BaseModel):
    """Request payload for updating basic learner profile info (email is read-only)."""

    full_name: str = Field(min_length=1, max_length=120)
    education_level: str | None = Field(default=None, max_length=120)
    bio: str | None = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("full_name must not be blank.")
        return stripped


class TargetRoleUpdateRequest(BaseModel):
    """Request payload to set or replace the single active target job role (BR-01)."""

    role_id: int = Field(gt=0)


class TargetRoleResponse(BaseModel):
    """Response payload after updating a learner's active target role."""

    learner_id: int
    target_role_id: int
    target_role_name: str


class AddSkillRequest(BaseModel):
    """Request payload to add a canonical skill to the learner profile."""

    skill_id: int = Field(gt=0)


class AddSkillResponse(BaseModel):
    """Response payload after adding a skill to the learner profile."""

    learner_id: int
    skill_id: int
    skill_name: str
    acquired_source: str


class CompletedCourseRequest(BaseModel):
    """Request payload to record a previously completed course."""

    course_id: int = Field(gt=0)
    assessment_score: int = Field(ge=0, le=100)


class CompletedCourseResponse(BaseModel):
    """Response payload after recording a completed course."""

    progress_id: int
    learner_id: int
    course_id: int
    status: str
    completed_at: datetime
