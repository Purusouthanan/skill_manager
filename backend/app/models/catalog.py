"""Catalog ORM entities: Skill, JobRole, RoleSkill, Course, CourseSkill."""

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Skill(Base):
    """Canonical master skill entity."""

    __tablename__ = "skills"

    skill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    skill_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    category: Mapped[str | None] = mapped_column(String(80), nullable=True)


class JobRole(Base):
    """Predefined target career role entity."""

    __tablename__ = "job_roles"

    role_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    role_skills: Mapped[list["RoleSkill"]] = relationship(
        "RoleSkill", back_populates="role", cascade="all, delete-orphan"
    )


class RoleSkill(Base):
    """Join table linking job roles to required skills."""

    __tablename__ = "role_skills"
    __table_args__ = (
        UniqueConstraint("role_id", "skill_id", name="uq_role_skill"),
    )

    role_skill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("job_roles.role_id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.skill_id", ondelete="RESTRICT"), nullable=False, index=True
    )

    role: Mapped["JobRole"] = relationship("JobRole", back_populates="role_skills")
    skill: Mapped["Skill"] = relationship("Skill")


class Course(Base):
    """Predefined curated learning course entity."""

    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint(
            "difficulty_level IN ('Beginner', 'Intermediate', 'Advanced')",
            name="ck_course_difficulty_level",
        ),
        CheckConstraint("estimated_hours > 0", name="ck_course_estimated_hours"),
    )

    course_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty_level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    estimated_hours: Mapped[float] = mapped_column(Numeric(5, 1), nullable=False)

    course_skills: Mapped[list["CourseSkill"]] = relationship(
        "CourseSkill", back_populates="course", cascade="all, delete-orphan"
    )


class CourseSkill(Base):
    """Join table mapping each course to the skills it teaches."""

    __tablename__ = "course_skills"
    __table_args__ = (
        UniqueConstraint("course_id", "skill_id", name="uq_course_skill"),
    )

    course_skill_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("courses.course_id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.skill_id", ondelete="RESTRICT"), nullable=False, index=True
    )

    course: Mapped["Course"] = relationship("Course", back_populates="course_skills")
    skill: Mapped["Skill"] = relationship("Skill")
