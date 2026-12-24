"""FastAPI router for Module 3: Learning Recommendation (Owner: Sowmiya)."""

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import authorize_learner_access, get_current_learner
from app.models.learner import Learner
from app.schemas.recommendation import DifficultyLevel, RecommendationResponse
from app.services.recommendation_service import RecommendationService

router = APIRouter(prefix="/learners", tags=["Learning Recommendation"])


def get_recommendation_service(
    db: Session = Depends(get_db),
) -> RecommendationService:
    """Provide a RecommendationService instance scoped to the current DB session."""
    return RecommendationService(db)


@router.get(
    "/{learner_id}/recommendations",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get recommended courses for a learner's missing skills",
)
def get_learner_recommendations(
    learner_id: int = Path(gt=0, description="Authenticated learner ID"),
    difficulty_level: DifficultyLevel | None = Query(
        default=None,
        description="Optional filter: Beginner, Intermediate, or Advanced",
    ),
    skill_id: int | None = Query(
        default=None,
        gt=0,
        description="Optional canonical missing skill ID filter",
    ),
    current_learner: Learner = Depends(get_current_learner),
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationResponse:
    """Return deduplicated, uncompleted courses mapped to missing skills (BR-11)."""
    authorize_learner_access(learner_id, current_learner)
    return service.get_recommendations(
        learner_id,
        difficulty_level=difficulty_level,
        skill_id=skill_id,
    )

