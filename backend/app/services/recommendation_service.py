"""Business logic service for Module 3: Learning Recommendation (Owner: Sowmiya)."""

import importlib
from collections.abc import Mapping
from typing import Any, Protocol

from sqlalchemy.orm import Session

from app.core.exceptions import AppException
from app.repositories.course_repository import CourseRepository
from app.schemas.recommendation import (
    DifficultyLevel,
    MatchedSkillItem,
    RecommendationResponse,
    RecommendedCourseItem,
)


class SkillGapProvider(Protocol):
    """Agreed interface for Selva's SkillGapService."""

    def get_skill_gap(self, learner_id: int) -> Any:
        """Compute skill gap data for the given learner_id."""


class CompletedCoursesProvider(Protocol):
    """Agreed interface for Praneesh's ProgressRepository."""

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        """Return course_id values where the learner's status is 'Completed'."""


def _get_field(obj: Any, key: str, default: Any = None) -> Any:
    """Read a field from either a mapping (dict) or an attribute-based DTO."""
    if isinstance(obj, Mapping):
        return obj.get(key, default)
    return getattr(obj, key, default)


class RecommendationService:
    """Deterministic, rule-based course recommendation service (FR-REC-01 to FR-REC-07, BR-11)."""

    def __init__(
        self,
        db: Session,
        *,
        course_repository: CourseRepository | None = None,
        skill_gap_service: SkillGapProvider | None = None,
        progress_repository: CompletedCoursesProvider | None = None,
    ) -> None:
        self.db = db
        self.course_repo = course_repository or CourseRepository(db)
        self._skill_gap_service = skill_gap_service
        self._progress_repo = progress_repository

    def _resolve_skill_gap_service(self) -> SkillGapProvider:
        """Resolve Selva's SkillGapService lazily."""
        if self._skill_gap_service is not None:
            return self._skill_gap_service

        try:
            module = importlib.import_module("app.services.skill_gap_service")
            skill_gap_cls = getattr(module, "SkillGapService")
        except ImportError as exc:
            raise AppException(
                status_code=503,
                code="DEPENDENCY_NOT_AVAILABLE",
                message="SkillGapService module is not yet available for integration.",
            ) from exc

        return skill_gap_cls(self.db)

    def _resolve_progress_repository(self) -> CompletedCoursesProvider:
        """Resolve Praneesh's ProgressRepository lazily."""
        if self._progress_repo is not None:
            return self._progress_repo

        try:
            module = importlib.import_module("app.repositories.progress_repository")
            progress_repo_cls = getattr(module, "ProgressRepository")
        except ImportError as exc:
            raise AppException(
                status_code=503,
                code="DEPENDENCY_NOT_AVAILABLE",
                message="ProgressRepository module is not yet available for integration.",
            ) from exc

        return progress_repo_cls(self.db)

    def get_recommendations(
        self,
        learner_id: int,
        *,
        difficulty_level: DifficultyLevel | None = None,
        skill_id: int | None = None,
    ) -> RecommendationResponse:
        """Return deduplicated uncompleted courses mapped to the learner's missing skills."""
        skill_gap = self._resolve_skill_gap_service().get_skill_gap(learner_id)

        role_id: int = _get_field(skill_gap, "role_id")
        role_name: str = _get_field(skill_gap, "role_name")
        raw_missing_skills: list[Any] = list(_get_field(skill_gap, "missing_skills", []) or [])

        missing_skill_map: dict[int, str] = {}
        for skill in raw_missing_skills:
            sid = _get_field(skill, "skill_id")
            sname = _get_field(skill, "skill_name")
            if sid is None or sname is None:
                continue
            sid_int = int(sid)
            if sid_int not in missing_skill_map:
                missing_skill_map[sid_int] = str(sname)

        missing_skill_count = len(missing_skill_map)
        if missing_skill_count == 0:
            return RecommendationResponse(
                learner_id=learner_id,
                role_id=role_id,
                role_name=role_name,
                missing_skill_count=0,
                recommended_courses=[],
            )

        if skill_id is not None:
            if skill_id not in missing_skill_map:
                return RecommendationResponse(
                    learner_id=learner_id,
                    role_id=role_id,
                    role_name=role_name,
                    missing_skill_count=missing_skill_count,
                    recommended_courses=[],
                )
            target_skill_ids = [skill_id]
        else:
            target_skill_ids = list(missing_skill_map.keys())

        completed_course_ids = set(
            self._resolve_progress_repository().get_completed_course_ids(learner_id)
        )

        courses = self.course_repo.get_courses_by_skill_ids(
            target_skill_ids,
            difficulty_level=difficulty_level.value if difficulty_level is not None else None,
            exclude_course_ids=list(completed_course_ids) if completed_course_ids else None,
        )

        recommended_courses: list[RecommendedCourseItem] = []
        seen_course_ids: set[int] = set()

        for course in courses:
            if course.course_id in seen_course_ids or course.course_id in completed_course_ids:
                continue

            matched_skill_ids = sorted(
                {
                    cs.skill_id
                    for cs in course.course_skills
                    if cs.skill_id in missing_skill_map
                }
            )
            if not matched_skill_ids:
                continue

            matched_missing_skills = [
                MatchedSkillItem(
                    skill_id=sid,
                    skill_name=missing_skill_map[sid],
                )
                for sid in matched_skill_ids
            ]

            recommended_courses.append(
                RecommendedCourseItem(
                    course_id=course.course_id,
                    title=course.title,
                    description=course.description,
                    difficulty_level=DifficultyLevel(course.difficulty_level),
                    estimated_hours=float(course.estimated_hours),
                    matched_missing_skills=matched_missing_skills,
                )
            )
            seen_course_ids.add(course.course_id)

        return RecommendationResponse(
            learner_id=learner_id,
            role_id=role_id,
            role_name=role_name,
            missing_skill_count=missing_skill_count,
            recommended_courses=recommended_courses,
        )
