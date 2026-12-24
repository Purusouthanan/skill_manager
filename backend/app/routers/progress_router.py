"""FastAPI router for Module 4: Progress Tracking.

Owner: Praneesh
Endpoints (SYSTEM_ARCHITECTURE.md Section 5.6):
    - GET /api/v1/learners/{learner_id}/progress
    - PUT /api/v1/learners/{learner_id}/progress/{course_id}
    - PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment

Thin router: NO SQLAlchemy queries and NO business rules.
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_learner
from app.repositories.catalog_repository import CatalogRepository
from app.repositories.learner_repository import LearnerRepository
from app.repositories.progress_repository import ProgressRepository
from app.schemas.progress import (
    AssessmentResponse,
    AssessmentUpsertRequest,
    CourseProgressItemResponse,
    ProgressListResponse,
    ProgressUpdateRequest,
)
from app.services.progress_service import ProgressDomainError, ProgressService

router = APIRouter(prefix="/api/v1/learners", tags=["Progress Tracking"])


def _raise_http_error(status_code: int, code: str, message: str, details: list[Any] | None = None) -> None:
    raise HTTPException(
        status_code=status_code,
        detail={
            "error": {
                "code": code,
                "message": message,
                "details": details or [],
            }
        },
    )


def _authorize_learner(learner_id: int, current_learner: Any) -> None:
    current_id = getattr(current_learner, "learner_id", None)
    if current_id != learner_id:
        _raise_http_error(
            status_code=403,
            code="FORBIDDEN",
            message="You are not authorized to access another learner's progress.",
        )


def _build_progress_service(db: Session) -> ProgressService:
    return ProgressService(
        progress_repo=ProgressRepository(db),
        catalog_repo=CatalogRepository(db),
        learner_repo=LearnerRepository(db),
    )


@router.get(
    "/{learner_id}/progress",
    response_model=ProgressListResponse,
    summary="List tracked courses and overall completion percentage",
)
def get_learner_progress(
    learner_id: int,
    db: Session = Depends(get_db),
    current_learner: Any = Depends(get_current_learner),
) -> ProgressListResponse:
    """Return all tracked courses for the learner and overall completion % (BR-05)."""
    _authorize_learner(learner_id, current_learner)
    service = _build_progress_service(db)
    try:
        return service.get_progress(learner_id=learner_id)
    except ProgressDomainError as exc:
        _raise_http_error(exc.status_code, exc.code, exc.message, exc.details)


@router.put(
    "/{learner_id}/progress/{course_id}",
    response_model=CourseProgressItemResponse,
    summary="Create or update course status and progress percentage",
)
def update_course_progress(
    learner_id: int,
    course_id: int,
    payload: ProgressUpdateRequest,
    db: Session = Depends(get_db),
    current_learner: Any = Depends(get_current_learner),
) -> CourseProgressItemResponse:
    """Update status/progress (BR-06 to BR-09). Syncs mapped skills on completion."""
    _authorize_learner(learner_id, current_learner)
    service = _build_progress_service(db)
    try:
        return service.update_progress(
            learner_id=learner_id,
            course_id=course_id,
            status=payload.status,
            progress_pct=payload.progress_pct,
        )
    except ProgressDomainError as exc:
        _raise_http_error(exc.status_code, exc.code, exc.message, exc.details)


@router.put(
    "/{learner_id}/progress/{course_id}/assessment",
    response_model=AssessmentResponse,
    summary="Record or update an assessment score (0-100)",
)
def upsert_course_assessment(
    learner_id: int,
    course_id: int,
    payload: AssessmentUpsertRequest,
    db: Session = Depends(get_db),
    current_learner: Any = Depends(get_current_learner),
) -> AssessmentResponse:
    """Create or update the active assessment score for a course (BR-08)."""
    _authorize_learner(learner_id, current_learner)
    service = _build_progress_service(db)
    try:
        return service.upsert_assessment(
            learner_id=learner_id,
            course_id=course_id,
            score=payload.score,
        )
    except ProgressDomainError as exc:
        _raise_http_error(exc.status_code, exc.code, exc.message, exc.details)
