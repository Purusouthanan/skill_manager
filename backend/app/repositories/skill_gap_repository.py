"""Read-only access to the skills required by a target role."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import RoleSkill, Skill


class SkillGapRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_required_skills(self, role_id: int) -> list[Skill]:
        statement = (
            select(Skill)
            .join(RoleSkill, RoleSkill.skill_id == Skill.skill_id)
            .where(RoleSkill.role_id == role_id)
            .order_by(Skill.skill_id)
        )
        return list(self.db.scalars(statement))
