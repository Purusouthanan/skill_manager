"""Pydantic schemas for Module 3: Learning Recommendation (Owner: Sowmiya)."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class DifficultyLevel(str, Enum):
    """Supported course difficulty levels matching the database CHECK constraint."""

    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"


class MatchedSkillItem(BaseModel):
    """Canonical skill entry included in a recommended course's matched skills."""

    model_config = ConfigDict(from_attributes=True)

    skill_id: int
    skill_name: str


class RecommendedCourseItem(BaseModel):
    """Single recommended course item returned to the learner."""

    model_config = ConfigDict(from_attributes=True)

    course_id: int
    title: str
    description: str
    difficulty_level: DifficultyLevel
    estimated_hours: float
    matched_missing_skills: list[MatchedSkillItem] = Field(default_factory=list)


class RecommendationResponse(BaseModel):
    """Response payload for GET /api/v1/learners/{learner_id}/recommendations."""

    learner_id: int
    role_id: int
    role_name: str
    missing_skill_count: int
    recommended_courses: list[RecommendedCourseItem] = Field(default_factory=list)

