"""Business logic service for Module 4: Progress Tracking.

Owner: Praneesh
Enforces PRD business rules:
    - BR-05: Overall Course Completion Percentage formula & edge cases
    - BR-06: Allowed statuses ('Not Started', 'In Progress', 'Completed')
    - BR-07: Individual course progress percentage rules
    - BR-08: Assessment score range (0-100) and passing threshold (>= 60)
    - BR-09: Transactional completion sync to learner_skills
    - BR-12: Half-up rounding to 2 decimal places

Contains NO direct SQLAlchemy queries and NO FastAPI HTTP objects.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Optional, Protocol

from app.schemas.progress import (
    AssessmentResponse,
    CourseProgressItemResponse,
    CourseStatus,
    ProgressListResponse,
    ProgressSkillRef,
)

PASSING_SCORE_THRESHOLD = 60
DEFAULT_IN_PROGRESS_PCT = 50


def round_half_up_2dp(value: float | int | Decimal) -> float:
    """Round a numeric value to 2 decimal places using standard half-up rounding (BR-12)."""
    quantized = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(quantized)


def calculate_overall_completion_pct(
    completed_target_courses_count: int,
    total_target_courses_count: int,
    skill_coverage_pct: float = 0.0,
) -> float:
    """Compute Overall Course Completion Percentage (BR-05, BR-12).

    Formula:
        (Completed Tracked Courses for Current Target Role /
         Total Recommended + Completed Target-Role Courses) * 100

    Edge case (BR-05):
        If there are zero courses to track, return 100.00 when skill coverage
        is 100.00%, otherwise return 0.00.
    """
    if total_target_courses_count <= 0:
        return 100.00 if round_half_up_2dp(skill_coverage_pct) == 100.00 else 0.00

    ratio = (
        Decimal(completed_target_courses_count)
        / Decimal(total_target_courses_count)
    ) * Decimal("100")
    return round_half_up_2dp(ratio)


class ProgressDomainError(Exception):
    """Standardized domain exception matching SYSTEM_ARCHITECTURE.md Section 5.1."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Optional[list[dict[str, Any]]] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


class ProgressRepositoryProtocol(Protocol):
    """Protocol satisfied by ProgressRepository."""

    def get_by_learner_and_course(self, learner_id: int, course_id: int) -> Any: ...
    def list_by_learner(self, learner_id: int) -> list[Any]: ...
    def get_completed_course_ids(self, learner_id: int) -> list[int]: ...
    def create_progress(
        self,
        learner_id: int,
        course_id: int,
        status: str = "Not Started",
        progress_pct: int = 0,
        completed_at: Optional[datetime] = None,
    ) -> Any: ...
    def update_progress(
        self,
        record: Any,
        status: str,
        progress_pct: int,
        completed_at: Optional[datetime],
    ) -> Any: ...
    def upsert_assessment(self, progress_id: int, score: int) -> Any: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
    def refresh(self, instance: object) -> None: ...


class CatalogReadRepositoryProtocol(Protocol):
    """Integration interface for Purusouth/Sowmiya's CatalogRepository."""

    def get_course_by_id(self, course_id: int) -> Any: ...
    def list_courses_by_ids(self, course_ids: list[int]) -> list[Any]: ...


class LearnerSyncRepositoryProtocol(Protocol):
    """Integration interface for Sudharsan's LearnerRepository.

    Matches IMPLEMENTATION_PLAN.md Section 3.2:
        LearnerRepository.add_skill(learner_id, skill_id, acquired_source='CourseCompletion')
    """

    def get_by_id(self, learner_id: int) -> Any: ...
    def add_skill(
        self,
        learner_id: int,
        skill_id: int,
        acquired_source: str = "CourseCompletion",
    ) -> Any: ...


class SkillGapSummaryProtocol(Protocol):
    """Optional read-only context supplied for target-role BR-05 calculation."""

    def get_target_role_course_context(
        self,
        learner_id: int,
    ) -> tuple[set[int], float]: ...


def _extract_mapped_skills(course: Any) -> list[ProgressSkillRef]:
    """Normalize mapped skills from either ORM relationships or dicts."""
    if course is None:
        return []
    raw_skills = _course_field(course, "mapped_skills")
    if raw_skills is None:
        raw_skills = _course_field(course, "skills")
    if raw_skills is None:
        course_skills = _course_field(course, "course_skills")
        if course_skills is not None:
            raw_skills = [getattr(cs, "skill", cs) for cs in course_skills]
    if not raw_skills:
        return []

    result: list[ProgressSkillRef] = []
    seen: set[int] = set()
    for skill in raw_skills:
        skill_id = getattr(skill, "skill_id", None) if not isinstance(skill, dict) else skill.get("skill_id")
        skill_name = getattr(skill, "skill_name", None) if not isinstance(skill, dict) else skill.get("skill_name")
        if skill_id is None or skill_id in seen:
            continue
        seen.add(skill_id)
        result.append(ProgressSkillRef(skill_id=skill_id, skill_name=skill_name or ""))
    return result


def _course_field(course: Any, field: str, default: Any = None) -> Any:
    if course is None:
        return default
    if isinstance(course, dict):
        return course.get(field, default)
    return getattr(course, field, default)


class ProgressService:
    """Implements all Progress Tracking rules (BR-05 through BR-09, BR-12)."""

    def __init__(
        self,
        progress_repo: ProgressRepositoryProtocol,
        catalog_repo: CatalogReadRepositoryProtocol,
        learner_repo: LearnerSyncRepositoryProtocol,
    ) -> None:
        self.progress_repo = progress_repo
        self.catalog_repo = catalog_repo
        self.learner_repo = learner_repo

    def _ensure_learner_exists(self, learner_id: int) -> Any:
        learner = self.learner_repo.get_by_id(learner_id)
        if learner is None:
            raise ProgressDomainError(
                status_code=404,
                code="NOT_FOUND",
                message=f"Learner {learner_id} was not found.",
            )
        return learner

    def _ensure_course_exists(self, course_id: int) -> Any:
        course = self.catalog_repo.get_course_by_id(course_id)
        if course is None:
            raise ProgressDomainError(
                status_code=404,
                code="NOT_FOUND",
                message=f"Course {course_id} was not found.",
            )
        return course

    def _resolve_progress_pct_and_completed_at(
        self,
        current_status: Optional[str],
        current_completed_at: Optional[datetime],
        target_status: CourseStatus,
        requested_pct: Optional[int],
        assessment_score: Optional[int],
    ) -> tuple[int, Optional[datetime]]:
        """Apply BR-06, BR-07, and BR-08 state transition rules."""
        # PRD Section 9.3: Completed courses stay Completed.
        if (
            current_status == CourseStatus.COMPLETED.value
            and target_status != CourseStatus.COMPLETED
        ):
            raise ProgressDomainError(
                status_code=400,
                code="INVALID_STATUS_TRANSITION",
                message=(
                    "A completed course cannot revert to Not Started or In Progress. "
                    "You may update its assessment score if the new score is at least 60."
                ),
            )

        if target_status == CourseStatus.NOT_STARTED:
            return 0, None

        if target_status == CourseStatus.IN_PROGRESS:
            if requested_pct is None:
                return DEFAULT_IN_PROGRESS_PCT, None
            if not (1 <= requested_pct <= 99):
                raise ProgressDomainError(
                    status_code=400,
                    code="INVALID_PROGRESS_RANGE",
                    message="In Progress courses must have progress_pct between 1 and 99 (BR-07).",
                )
            return requested_pct, None

        # target_status == CourseStatus.COMPLETED
        if assessment_score is None or assessment_score < PASSING_SCORE_THRESHOLD:
            raise ProgressDomainError(
                status_code=400,
                code="PASSING_SCORE_REQUIRED",
                message=(
                    f"A passing assessment score of at least {PASSING_SCORE_THRESHOLD} "
                    "is required before marking a course as Completed (BR-08)."
                ),
            )
        completed_at = current_completed_at or datetime.now(timezone.utc)
        return 100, completed_at

    def _to_item_response(self, record: Any, course: Any) -> CourseProgressItemResponse:
        assessment = getattr(record, "assessment", None)
        estimated_hours_raw = _course_field(course, "estimated_hours")
        estimated_hours = (
            float(estimated_hours_raw) if estimated_hours_raw is not None else None
        )
        return CourseProgressItemResponse(
            progress_id=record.progress_id,
            learner_id=record.learner_id,
            course_id=record.course_id,
            title=str(_course_field(course, "title", f"Course #{record.course_id}")),
            description=_course_field(course, "description"),
            difficulty_level=_course_field(course, "difficulty_level"),
            estimated_hours=estimated_hours,
            mapped_skills=_extract_mapped_skills(course),
            status=CourseStatus(record.status),
            progress_pct=record.progress_pct,
            assessment_score=assessment.score if assessment is not None else None,
            completed_at=record.completed_at,
            updated_at=record.updated_at,
        )

    def _sync_course_skills_to_learner(self, learner_id: int, course: Any) -> None:
        """Idempotently add all mapped skills of a completed course (BR-09, BR-03)."""
        for skill in _extract_mapped_skills(course):
            self.learner_repo.add_skill(
                learner_id=learner_id,
                skill_id=skill.skill_id,
                acquired_source="CourseCompletion",
            )

    def get_progress(
        self,
        learner_id: int,
        target_role_course_ids: Optional[set[int]] = None,
        skill_coverage_pct: float = 0.0,
    ) -> ProgressListResponse:
        """List tracked courses and compute Overall Course Completion Percentage (BR-05)."""
        self._ensure_learner_exists(learner_id)
        records = self.progress_repo.list_by_learner(learner_id)

        course_ids = [r.course_id for r in records]
        courses_by_id: dict[int, Any] = {}
        if course_ids:
            for course in self.catalog_repo.list_courses_by_ids(course_ids):
                cid = _course_field(course, "course_id")
                if cid is not None:
                    courses_by_id[int(cid)] = course

        items = [
            self._to_item_response(record, courses_by_id.get(record.course_id))
            for record in records
        ]

        completed_records = [r for r in records if r.status == CourseStatus.COMPLETED.value]
        completed_count = len(completed_records)
        total_tracked_count = len(records)

        if target_role_course_ids is not None:
            completed_target_count = sum(
                1 for r in completed_records if r.course_id in target_role_course_ids
            )
            overall_pct = calculate_overall_completion_pct(
                completed_target_courses_count=completed_target_count,
                total_target_courses_count=len(target_role_course_ids),
                skill_coverage_pct=skill_coverage_pct,
            )
        else:
            overall_pct = calculate_overall_completion_pct(
                completed_target_courses_count=completed_count,
                total_target_courses_count=total_tracked_count,
                skill_coverage_pct=skill_coverage_pct,
            )

        return ProgressListResponse(
            learner_id=learner_id,
            overall_completion_pct=overall_pct,
            completed_count=completed_count,
            total_tracked_count=total_tracked_count,
            items=items,
        )

    def update_progress(
        self,
        learner_id: int,
        course_id: int,
        status: CourseStatus,
        progress_pct: Optional[int] = None,
    ) -> CourseProgressItemResponse:
        """Create or update course progress and atomically sync skills on completion."""
        self._ensure_learner_exists(learner_id)
        course = self._ensure_course_exists(course_id)

        existing = self.progress_repo.get_by_learner_and_course(learner_id, course_id)
        current_status = existing.status if existing is not None else None
        current_completed_at = existing.completed_at if existing is not None else None
        assessment_score = (
            existing.assessment.score
            if existing is not None and existing.assessment is not None
            else None
        )

        resolved_pct, resolved_completed_at = self._resolve_progress_pct_and_completed_at(
            current_status=current_status,
            current_completed_at=current_completed_at,
            target_status=status,
            requested_pct=progress_pct,
            assessment_score=assessment_score,
        )

        transitioned_to_completed = (
            status == CourseStatus.COMPLETED
            and current_status != CourseStatus.COMPLETED.value
        )

        try:
            if existing is None:
                record = self.progress_repo.create_progress(
                    learner_id=learner_id,
                    course_id=course_id,
                    status=status.value,
                    progress_pct=resolved_pct,
                    completed_at=resolved_completed_at,
                )
            else:
                record = self.progress_repo.update_progress(
                    record=existing,
                    status=status.value,
                    progress_pct=resolved_pct,
                    completed_at=resolved_completed_at,
                )

            if transitioned_to_completed:
                self._sync_course_skills_to_learner(learner_id, course)

            self.progress_repo.commit()
            self.progress_repo.refresh(record)
        except Exception:
            self.progress_repo.rollback()
            raise

        return self._to_item_response(record, course)

    def upsert_assessment(
        self,
        learner_id: int,
        course_id: int,
        score: int,
    ) -> AssessmentResponse:
        """Record or update an assessment score (0-100) for a course (BR-08)."""
        self._ensure_learner_exists(learner_id)
        self._ensure_course_exists(course_id)

        if not isinstance(score, int) or isinstance(score, bool) or not (0 <= score <= 100):
            raise ProgressDomainError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Assessment score must be an integer between 0 and 100.",
            )

        existing = self.progress_repo.get_by_learner_and_course(learner_id, course_id)
        if (
            existing is not None
            and existing.status == CourseStatus.COMPLETED.value
            and score < PASSING_SCORE_THRESHOLD
        ):
            raise ProgressDomainError(
                status_code=400,
                code="PASSING_SCORE_REQUIRED",
                message=(
                    f"Completed courses must retain an assessment score of at least "
                    f"{PASSING_SCORE_THRESHOLD} (BR-08)."
                ),
            )

        try:
            record = existing
            if record is None:
                record = self.progress_repo.create_progress(
                    learner_id=learner_id,
                    course_id=course_id,
                    status=CourseStatus.NOT_STARTED.value,
                    progress_pct=0,
                    completed_at=None,
                )

            assessment = self.progress_repo.upsert_assessment(
                progress_id=record.progress_id,
                score=score,
            )
            self.progress_repo.commit()
            self.progress_repo.refresh(assessment)
        except Exception:
            self.progress_repo.rollback()
            raise

        return AssessmentResponse(
            assessment_id=assessment.assessment_id,
            progress_id=assessment.progress_id,
            course_id=course_id,
            score=assessment.score,
            recorded_at=assessment.recorded_at,
            updated_at=assessment.updated_at,
        )
