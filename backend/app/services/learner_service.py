"""Business logic for Learner Profile Management (Owner: Sudharsan)."""

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models.learner import Learner
from app.repositories.learner_repository import LearnerRepository
from app.schemas.learner import (
    AddSkillResponse,
    CompletedCourseRequest,
    CompletedCourseResponse,
    LearnerProfileResponse,
    LearnerSkillItem,
    LearnerUpdateRequest,
    TargetRoleResponse,
)

PASSING_SCORE_THRESHOLD = 60


class LearnerService:
    """Implements FR-PRO-01 through FR-PRO-06 and BR-01, BR-03, BR-08, BR-09, BR-10."""

    def __init__(self, db: Session) -> None:
        self.repo = LearnerRepository(db)

    def _get_learner_or_404(self, learner_id: int) -> Learner:
        learner = self.repo.get_by_id(learner_id)
        if learner is None:
            raise NotFoundException(message=f"Learner {learner_id} was not found.")
        return learner

    def _build_profile_response(self, learner: Learner) -> LearnerProfileResponse:
        skills = [
            LearnerSkillItem(
                skill_id=ls.skill.skill_id,
                skill_name=ls.skill.skill_name,
                category=ls.skill.category,
                acquired_source=ls.acquired_source,
            )
            for ls in sorted(learner.learner_skills, key=lambda item: item.skill.skill_name.lower())
        ]
        completed_course_ids = self.repo.get_completed_course_ids(learner.learner_id)
        return LearnerProfileResponse(
            learner_id=learner.learner_id,
            full_name=learner.full_name,
            email=learner.email,
            education_level=learner.education_level,
            bio=learner.bio,
            target_role_id=learner.target_role_id,
            target_role_name=learner.target_role.role_name if learner.target_role else None,
            current_skills=skills,
            completed_course_ids=completed_course_ids,
        )

    def get_profile(self, learner_id: int) -> LearnerProfileResponse:
        """Retrieve complete learner profile summary (FR-PRO-06)."""
        learner = self._get_learner_or_404(learner_id)
        return self._build_profile_response(learner)

    def update_profile(
        self, learner_id: int, payload: LearnerUpdateRequest
    ) -> LearnerProfileResponse:
        """Update basic learner profile info while keeping email read-only (FR-PRO-01)."""
        learner = self._get_learner_or_404(learner_id)
        self.repo.update_profile(
            learner,
            full_name=payload.full_name,
            education_level=payload.education_level,
            bio=payload.bio,
        )
        refreshed = self._get_learner_or_404(learner_id)
        return self._build_profile_response(refreshed)

    def set_target_role(self, learner_id: int, role_id: int) -> TargetRoleResponse:
        """Set or replace the single active target career role (FR-PRO-03, BR-01)."""
        learner = self._get_learner_or_404(learner_id)
        role = self.repo.get_job_role(role_id)
        if role is None:
            raise NotFoundException(message=f"Job role {role_id} was not found.")

        self.repo.update_target_role(learner, role.role_id)
        return TargetRoleResponse(
            learner_id=learner.learner_id,
            target_role_id=role.role_id,
            target_role_name=role.role_name,
        )

    def add_skill(self, learner_id: int, skill_id: int) -> AddSkillResponse:
        """Add a canonical skill to the learner profile, preventing duplicates (FR-PRO-02, BR-03)."""
        self._get_learner_or_404(learner_id)
        skill = self.repo.get_skill(skill_id)
        if skill is None:
            raise NotFoundException(message=f"Skill {skill_id} was not found.")

        existing = self.repo.get_learner_skill(learner_id, skill_id)
        if existing is not None:
            raise ConflictException(
                message=f"Skill '{skill.skill_name}' is already in the learner's profile.",
                code="DUPLICATE_ENTRY",
            )

        entry = self.repo.add_skill(learner_id, skill_id, acquired_source="Manual")
        return AddSkillResponse(
            learner_id=learner_id,
            skill_id=skill.skill_id,
            skill_name=skill.skill_name,
            acquired_source=entry.acquired_source,
        )

    def remove_skill(self, learner_id: int, skill_id: int) -> None:
        """Remove a skill from the learner profile (FR-PRO-02, BR-10)."""
        self._get_learner_or_404(learner_id)
        learner_skill = self.repo.get_learner_skill(learner_id, skill_id)
        if learner_skill is None:
            raise NotFoundException(
                message=f"Skill {skill_id} is not assigned to learner {learner_id}."
            )
        self.repo.remove_skill(learner_skill)

    def record_completed_course(
        self, learner_id: int, payload: CompletedCourseRequest
    ) -> CompletedCourseResponse:
        """Record a previously completed course and sync mapped skills (FR-PRO-04, BR-08, BR-09)."""
        self._get_learner_or_404(learner_id)
        course = self.repo.get_course_with_skills(payload.course_id)
        if course is None:
            raise NotFoundException(message=f"Course {payload.course_id} was not found.")

        if payload.assessment_score < PASSING_SCORE_THRESHOLD:
            raise BadRequestException(
                code="PASSING_SCORE_REQUIRED",
                message=(
                    f"An assessment score of at least {PASSING_SCORE_THRESHOLD} "
                    "is required to mark a course as Completed."
                ),
            )

        existing = self.repo.get_course_progress(learner_id, payload.course_id)
        if existing is not None and existing.status == "Completed":
            raise ConflictException(
                message=f"Course {payload.course_id} is already marked as Completed.",
                code="DUPLICATE_ENTRY",
            )

        progress = self.repo.record_completed_course(
            learner_id=learner_id,
            course=course,
            assessment_score=payload.assessment_score,
        )
        return CompletedCourseResponse(
            progress_id=progress.progress_id,
            learner_id=progress.learner_id,
            course_id=progress.course_id,
            status=progress.status,
            completed_at=progress.completed_at,
        )
