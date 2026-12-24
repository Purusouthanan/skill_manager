"""FastAPI router for Module 5: Reports.

Owner: Praneesh
Endpoint (SYSTEM_ARCHITECTURE.md Section 5.7):
    - GET /api/v1/learners/{learner_id}/report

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
from app.schemas.report import LearnerReportResponse
from app.services.learner_service import LearnerService
from app.services.progress_service import ProgressDomainError, ProgressService
from app.services.recommendation_service import RecommendationService
from app.services.report_service import ReportService
from app.services.skill_gap_service import SkillGapService

router = APIRouter(prefix="/api/v1/learners", tags=["Reports"])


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
            message="You are not authorized to access another learner's report.",
        )


def _build_report_service(db: Session) -> ReportService:
    learner_repo = LearnerRepository(db)
    catalog_repo = CatalogRepository(db)
    progress_repo = ProgressRepository(db)

    learner_service = LearnerService(db)
    skill_gap_service = SkillGapService(db)
    recommendation_service = RecommendationService(db)
    progress_service = ProgressService(
        progress_repo=progress_repo,
        catalog_repo=catalog_repo,
        learner_repo=learner_repo,
    )
    return ReportService(
        learner_service=learner_service,
        skill_gap_service=skill_gap_service,
        recommendation_service=recommendation_service,
        progress_service=progress_service,
    )


@router.get(
    "/{learner_id}/report",
    response_model=LearnerReportResponse,
    summary="Get consolidated read-only learner report",
)
def get_learner_report(
    learner_id: int,
    db: Session = Depends(get_db),
    current_learner: Any = Depends(get_current_learner),
) -> LearnerReportResponse:
    """Return consolidated read-only report combining Modules 1-4 (FR-RPT-01 to FR-RPT-07)."""
    _authorize_learner(learner_id, current_learner)
    service = _build_report_service(db)
    try:
        return service.generate_report(learner_id=learner_id)
    except ProgressDomainError as exc:
        _raise_http_error(exc.status_code, exc.code, exc.message, exc.details)
