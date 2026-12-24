"""Compare canonical skills for the learner's current target role."""

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.repositories.learner_repository import LearnerRepository
from app.repositories.skill_gap_repository import SkillGapRepository
from app.schemas.skill_gap import GapSkill, SkillGapResponse


def calculate_coverage_pct(matched: int, required: int) -> float:
    if required == 0:
        return 0.0
    percentage = Decimal(100 * matched) / required
    return float(percentage.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


class SkillGapService:
    def __init__(self, db: Session) -> None:
        self.learners = LearnerRepository(db)
        self.roles = SkillGapRepository(db)

    def get_skill_gap(self, learner_id: int) -> SkillGapResponse:
        learner = self.learners.get_by_id(learner_id)
        if learner is None:
            raise NotFoundException("Learner not found.")
        role = learner.target_role
        if role is None:
            raise BadRequestException("TARGET_ROLE_NOT_SET", "Select a target role to view your skill gap.")

        required = self.roles.get_required_skills(role.role_id)
        current = {entry.skill_id: entry.skill for entry in learner.learner_skills}
        required_ids = {skill.skill_id for skill in required}
        matched = [GapSkill.model_validate(skill) for skill in required if skill.skill_id in current]
        missing = [GapSkill.model_validate(skill) for skill in required if skill.skill_id not in current]
        extra = [GapSkill.model_validate(current[key]) for key in sorted(current.keys() - required_ids)]

        return SkillGapResponse(
            learner_id=learner_id,
            role_id=role.role_id,
            role_name=role.role_name,
            total_required_count=len(required),
            matched_count=len(matched),
            missing_count=len(missing),
            skill_coverage_pct=calculate_coverage_pct(len(matched), len(required)),
            matched_skills=matched,
            missing_skills=missing,
            extra_skills=extra,
        )
