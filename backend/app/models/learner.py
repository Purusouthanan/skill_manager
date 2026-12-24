"""Learner Profile ORM entities: Learner and LearnerSkill (Owner: Sudharsan)."""

from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Learner(Base):
    """Learner account, basic profile details, and single active target career role."""

    __tablename__ = "learners"

    learner_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target_role_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("job_roles.role_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    education_level: Mapped[str | None] = mapped_column(String(120), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )

    target_role = relationship("JobRole")
    learner_skills: Mapped[list["LearnerSkill"]] = relationship(
        "LearnerSkill", back_populates="learner", cascade="all, delete-orphan"
    )


class LearnerSkill(Base):
    """Join table linking learners to their canonical current skills."""

    __tablename__ = "learner_skills"
    __table_args__ = (
        UniqueConstraint("learner_id", "skill_id", name="uq_learner_skill"),
        CheckConstraint(
            "acquired_source IN ('Manual', 'CourseCompletion')",
            name="ck_learner_skill_acquired_source",
        ),
    )

    learner_skill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("learners.learner_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    skill_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("skills.skill_id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    acquired_source: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Manual"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    learner: Mapped["Learner"] = relationship("Learner", back_populates="learner_skills")
    skill = relationship("Skill")
