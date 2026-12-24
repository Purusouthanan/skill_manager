"""Business logic for Module 4: Progress Tracking (Owner: Praneesh)."""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.learner import Learner
from app.models.progress import CourseProgress
from app.repositories.progress_repository import ProgressRepository
from app.schemas.progress import (
    AssessmentResponse,
    AssessmentUpdateRequest,
    CourseProgressItem,
    CourseStatus,
    ProgressListResponse,
    ProgressUpdateRequest,
)

PASSING_SCORE_THRESHOLD = 60
DEFAULT_IN_PROGRESS_PCT = 50


def calculate_overall_completion_pct(
    completed_count: int,
    recommended_count: int,
    *,
    skill_coverage_100: bool = False,
) -> float:
    """Calculate overall course completion % per PRD BR-05 and BR-12.

    Formula:
        completed_target_role_courses / (recommended_courses + completed_target_role_courses) * 100
    Rounded to 2 decimal places using half-up rounding.
    Zero-course case:
        100.00% if skill coverage is 100.00%, otherwise 0.00%.
    """
    denominator = recommended_count + completed_count
    if denominator == 0:
        return 100.0 if skill_coverage_100 else 0.0
    percentage = Decimal(100 * completed_count) / Decimal(denominator)
    return float(percentage.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


class ProgressService:
    """Implements FR-TRK-01 through FR-TRK-07 and BR-05 through BR-09, BR-12."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProgressRepository(db)

    def _get_learner_or_404(self, learner_id: int) -> Learner:
        learner = self.repo.get_learner(learner_id)
        if learner is None:
            raise NotFoundException(message=f"Learner {learner_id} was not found.")
        return learner

    def _to_item(self, record: CourseProgress, title: str) -> CourseProgressItem:
        return CourseProgressItem(
            progress_id=record.progress_id,
            learner_id=record.learner_id,
            course_id=record.course_id,
            title=title,
            status=CourseStatus(record.status),
            progress_pct=record.progress_pct,
            assessment_score=record.assessment.score if record.assessment is not None else None,
            completed_at=record.completed_at,
            updated_at=record.updated_at,
        )

    def compute_overall_completion(self, learner: Learner) -> float:
        """Compute BR-05 overall completion percentage for the learner's active target role."""
        if learner.target_role_id is None:
            return 0.0

        required_skill_ids = self.repo.get_required_skill_ids_for_role(learner.target_role_id)
        current_skill_ids = {ls.skill_id for ls in learner.learner_skills}
        missing_skill_ids = required_skill_ids - current_skill_ids

        completed_course_ids = set(self.repo.get_completed_course_ids(learner.learner_id))
        target_role_course_ids = self.repo.get_course_ids_by_skill_ids(required_skill_ids)
        completed_target_role_ids = completed_course_ids & target_role_course_ids

        recommended_course_ids = (
            self.repo.get_course_ids_by_skill_ids(missing_skill_ids) - completed_course_ids
        )

        skill_coverage_100 = bool(required_skill_ids) and len(missing_skill_ids) == 0
        return calculate_overall_completion_pct(
            completed_count=len(completed_target_role_ids),
            recommended_count=len(recommended_course_ids),
            skill_coverage_100=skill_coverage_100,
        )

    def get_progress(self, learner_id: int) -> ProgressListResponse:
        """List all tracked courses for a learner and their overall completion percentage."""
        learner = self._get_learner_or_404(learner_id)
        records = self.repo.get_progress_records(learner_id)
        items = [self._to_item(progress, course.title) for progress, course in records]
        overall_pct = self.compute_overall_completion(learner)
        return ProgressListResponse(
            learner_id=learner_id,
            overall_completion_pct=overall_pct,
            items=items,
        )

    def _resolve_progress_pct(
        self,
        *,
        target_status: CourseStatus,
        requested_pct: int | None,
        existing: CourseProgress | None,
    ) -> int:
        if target_status == CourseStatus.NOT_STARTED:
            return 0

        if target_status == CourseStatus.COMPLETED:
            return 100

        # In Progress: must be 1..99; default to 50 when first switching to In Progress.
        if requested_pct is None:
            if (
                existing is not None
                and existing.status == CourseStatus.IN_PROGRESS.value
                and 1 <= existing.progress_pct <= 99
            ):
                return existing.progress_pct
            return DEFAULT_IN_PROGRESS_PCT

        if requested_pct < 1 or requested_pct > 99:
            raise BadRequestException(
                code="INVALID_PROGRESS_PCT",
                message="progress_pct must be between 1 and 99 when status is 'In Progress'.",
            )
        return requested_pct

    def update_progress(
        self,
        learner_id: int,
        course_id: int,
        payload: ProgressUpdateRequest,
    ) -> CourseProgressItem:
        """Create or update course progress and enforce BR-06 through BR-09 atomically."""
        self._get_learner_or_404(learner_id)
        course = self.repo.get_course_with_skills(course_id)
        if course is None:
            raise NotFoundException(message=f"Course {course_id} was not found.")

        existing = self.repo.get_progress_record(learner_id, course_id)
        target_status = payload.status
        resolved_pct = self._resolve_progress_pct(
            target_status=target_status,
            requested_pct=payload.progress_pct,
            existing=existing,
        )

        # BR-08: Completing a course requires an existing passing assessment score (>= 60).
        if target_status == CourseStatus.COMPLETED:
            current_score = (
                existing.assessment.score
                if existing is not None and existing.assessment is not None
                else None
            )
            if current_score is None or current_score < PASSING_SCORE_THRESHOLD:
                raise BadRequestException(
                    code="PASSING_SCORE_REQUIRED",
                    message=(
                        f"An assessment score of at least {PASSING_SCORE_THRESHOLD} "
                        "is required before marking a course as Completed."
                    ),
                )

        now = datetime.now(timezone.utc)
        completed_at: datetime | None = None
        if target_status == CourseStatus.COMPLETED:
            completed_at = (
                existing.completed_at
                if existing is not None and existing.completed_at is not None
                else now
            )

        try:
            if existing is None:
                record = self.repo.create_progress(
                    learner_id=learner_id,
                    course_id=course_id,
                    status=target_status.value,
                    progress_pct=resolved_pct,
                    completed_at=completed_at,
                    now=now,
                    commit=False,
                )
            else:
                record = self.repo.update_progress(
                    existing,
                    status=target_status.value,
                    progress_pct=resolved_pct,
                    completed_at=completed_at,
                    now=now,
                    commit=False,
                )

            if target_status == CourseStatus.COMPLETED:
                self.repo.sync_course_skills(learner_id, course, commit=False)

            self.repo.commit()
            self.repo.refresh(record)
        except Exception:
            self.repo.rollback()
            raise

        return self._to_item(record, course.title)

    def update_assessment(
        self,
        learner_id: int,
        course_id: int,
        payload: AssessmentUpdateRequest,
    ) -> AssessmentResponse:
        """Record or update a learner's assessment score (0-100) for a course (BR-08)."""
        self._get_learner_or_404(learner_id)
        course = self.repo.get_course_with_skills(course_id)
        if course is None:
            raise NotFoundException(message=f"Course {course_id} was not found.")

        existing = self.repo.get_progress_record(learner_id, course_id)
        if (
            existing is not None
            and existing.status == CourseStatus.COMPLETED.value
            and payload.score < PASSING_SCORE_THRESHOLD
        ):
            raise BadRequestException(
                code="PASSING_SCORE_REQUIRED",
                message=(
                    f"Completed courses must maintain a passing assessment score "
                    f"of at least {PASSING_SCORE_THRESHOLD}."
                ),
            )

        now = datetime.now(timezone.utc)
        try:
            if existing is None:
                existing = self.repo.create_progress(
                    learner_id=learner_id,
                    course_id=course_id,
                    status=CourseStatus.NOT_STARTED.value,
                    progress_pct=0,
                    completed_at=None,
                    now=now,
                    commit=False,
                )

            assessment = self.repo.upsert_assessment(
                existing,
                score=payload.score,
                now=now,
                commit=False,
            )
            self.repo.commit()
            self.repo.refresh(assessment)
        except Exception:
            self.repo.rollback()
            raise

        return AssessmentResponse(
            assessment_id=assessment.assessment_id,
            progress_id=assessment.progress_id,
            course_id=course_id,
            score=assessment.score,
            recorded_at=assessment.recorded_at,
            updated_at=assessment.updated_at,
        )
