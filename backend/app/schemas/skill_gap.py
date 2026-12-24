"""Public skill-gap contract shared with recommendations and reports."""

from pydantic import BaseModel, ConfigDict


class GapSkill(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    skill_id: int
    skill_name: str


class SkillGapResponse(BaseModel):
    learner_id: int
    role_id: int
    role_name: str
    total_required_count: int
    matched_count: int
    missing_count: int
    skill_coverage_pct: float
    matched_skills: list[GapSkill]
    missing_skills: list[GapSkill]
    extra_skills: list[GapSkill]
