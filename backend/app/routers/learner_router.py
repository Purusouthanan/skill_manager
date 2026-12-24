"""FastAPI router for Learner Profile Management (Owner: Sudharsan)."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import authorize_learner_access, get_current_learner
from app.models.learner import Learner
from app.schemas.learner import (
    AddSkillRequest,
    AddSkillResponse,
    CompletedCourseRequest,
    CompletedCourseResponse,
    LearnerProfileResponse,
    LearnerUpdateRequest,
    TargetRoleResponse,
    TargetRoleUpdateRequest,
)
from app.services.learner_service import LearnerService

router = APIRouter(prefix="/learners", tags=["Learner Profile"])


@router.get(
    "/{learner_id}",
    response_model=LearnerProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch complete learner profile summary",
)
def get_learner_profile(
    learner_id: int,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> LearnerProfileResponse:
    """Return learner details, current skills, active target role, and completed courses."""
    authorize_learner_access(learner_id, current_learner)
    return LearnerService(db).get_profile(learner_id)


@router.put(
    "/{learner_id}",
    response_model=LearnerProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update basic learner profile info",
)
def update_learner_profile(
    learner_id: int,
    payload: LearnerUpdateRequest,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> LearnerProfileResponse:
    """Update full_name, education_level, and bio (email remains read-only)."""
    authorize_learner_access(learner_id, current_learner)
    return LearnerService(db).update_profile(learner_id, payload)


@router.put(
    "/{learner_id}/target-role",
    response_model=TargetRoleResponse,
    status_code=status.HTTP_200_OK,
    summary="Set or replace the active target career role",
)
def set_target_role(
    learner_id: int,
    payload: TargetRoleUpdateRequest,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> TargetRoleResponse:
    """Select or replace the learner's single active target job role (BR-01)."""
    authorize_learner_access(learner_id, current_learner)
    return LearnerService(db).set_target_role(learner_id, payload.role_id)


@router.post(
    "/{learner_id}/skills",
    response_model=AddSkillResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a canonical skill to the learner profile",
)
def add_learner_skill(
    learner_id: int,
    payload: AddSkillRequest,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> AddSkillResponse:
    """Add a skill from the canonical catalog, preventing duplicates (BR-03)."""
    authorize_learner_access(learner_id, current_learner)
    return LearnerService(db).add_skill(learner_id, payload.skill_id)


@router.delete(
    "/{learner_id}/skills/{skill_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a skill from the learner profile",
)
def remove_learner_skill(
    learner_id: int,
    skill_id: int,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> Response:
    """Remove a skill from the learner's current skills (BR-10)."""
    authorize_learner_access(learner_id, current_learner)
    LearnerService(db).remove_skill(learner_id, skill_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{learner_id}/completed-courses",
    response_model=CompletedCourseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a previously completed course",
)
def record_completed_course(
    learner_id: int,
    payload: CompletedCourseRequest,
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> CompletedCourseResponse:
    """Record a completed course with passing score >= 60 and sync its mapped skills (BR-09)."""
    authorize_learner_access(learner_id, current_learner)
    return LearnerService(db).record_completed_course(learner_id, payload)
