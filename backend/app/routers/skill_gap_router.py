"""Authenticated learner skill-gap endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import authorize_learner_access, get_current_learner
from app.models.learner import Learner
from app.schemas.skill_gap import SkillGapResponse
from app.services.skill_gap_service import SkillGapService

router = APIRouter(prefix="/learners", tags=["Skill Gap Analysis"])


@router.get(
    "/{learner_id}/skill-gap",
    responses={
        400: {"description": "Select a target role before requesting analysis."},
        401: {"description": "A valid learner token is required."},
        403: {"description": "Learners can only access their own analysis."},
    },
)
def get_skill_gap(
    learner_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_learner: Annotated[Learner, Depends(get_current_learner)],
) -> SkillGapResponse:
    """Compare current skills with the active target role and return coverage."""
    authorize_learner_access(learner_id, current_learner)
    return SkillGapService(db).get_skill_gap(learner_id)
