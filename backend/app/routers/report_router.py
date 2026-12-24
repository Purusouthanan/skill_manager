"""FastAPI router for Module 5: Reports (Owner: Praneesh)."""

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import authorize_learner_access, get_current_learner
from app.models.learner import Learner
from app.schemas.report import ReportResponse
from app.services.report_service import ReportService

router = APIRouter(prefix="/learners", tags=["Reports"])


@router.get(
    "/{learner_id}/report",
    response_model=ReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate a consolidated read-only learner report",
)
def get_learner_report(
    learner_id: int = Path(gt=0),
    db: Session = Depends(get_db),
    current_learner: Learner = Depends(get_current_learner),
) -> ReportResponse:
    """Return a read-only consolidated report aggregating Modules 1 through 4."""
    authorize_learner_access(learner_id, current_learner)
    return ReportService(db).generate_report(learner_id)
