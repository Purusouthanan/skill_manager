"""FastAPI router for Module 4: Progress Tracking (Owner: Praneesh)."""

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import authorize_learner_access, get_current_learner
from app.models.learner import Learner
from app.schemas.progress import (
    AssessmentResponse,
    AssessmentUpdateRequest,
    CourseProgressItem,
    ProgressListResponse,
    ProgressUpdateRequest,
)
from app.services.progress_service import ProgressService

router = APIRouter(prefix="/learners", tags=["Progress Tracking"])


@router.get(
    "/{learner_id}/progress",
    response_model=ProgressListResponse,
    status_code=status.HTTP_200_OK,
    summary="List tracked course progress and overall completion percentage",
)
def get_learner_progress(
    learner_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> ProgressListResponse:
    """Return all tracked courses and BR-05 overall completion percentage."""
    authorize_learner_access(learner_id, current_learner)
    return ProgressService(db).get_progress(learner_id)


@router.put(
    "/{learner_id}/progress/{course_id}",
    response_model=CourseProgressItem,
    status_code=status.HTTP_200_OK,
    summary="Create or update a learner's course status and progress percentage",
)
def update_course_progress(
    learner_id: int = Path(gt=0),
    course_id: int = Path(gt=0),
    payload: ProgressUpdateRequest = ...,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> CourseProgressItem:
    """Update course status and progress %, syncing mapped skills on completion (BR-06 to BR-09)."""
    authorize_learner_access(learner_id, current_learner)
    return ProgressService(db).update_progress(learner_id, course_id, payload)


@router.put(
    "/{learner_id}/progress/{course_id}/assessment",
    response_model=AssessmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Record or update an assessment score (0-100) for a course",
)
def update_course_assessment(
    learner_id: int = Path(gt=0),
    course_id: int = Path(gt=0),
    payload: AssessmentUpdateRequest = ...,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> AssessmentResponse:
    """Record or update a learner's assessment score for a course (BR-08)."""
    authorize_learner_access(learner_id, current_learner)
    return ProgressService(db).update_assessment(learner_id, course_id, payload)
