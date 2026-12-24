"""Read-only aggregation service for Module 5: Reports (Owner: Praneesh)."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.schemas.report import (
    ReportLearnerInfo,
    ReportLearningProgress,
    ReportResponse,
    ReportSkillSummary,
    ReportTargetRole,
)
from app.services.learner_service import LearnerService
from app.services.progress_service import ProgressService
from app.services.recommendation_service import RecommendationService
from app.services.skill_gap_service import SkillGapService


class ReportService:
    """Consolidates live read-only data from Modules 1-4 (FR-RPT-01 to FR-RPT-07).

    Does not duplicate formulas or mutate any database records.
    """

    def __init__(
        self,
        db: Session,
        *,
        learner_service: LearnerService | None = None,
        skill_gap_service: SkillGapService | None = None,
        recommendation_service: RecommendationService | None = None,
        progress_service: ProgressService | None = None,
    ) -> None:
        self.db = db
        self.learner_service = learner_service or LearnerService(db)
        self.skill_gap_service = skill_gap_service or SkillGapService(db)
        self.recommendation_service = recommendation_service or RecommendationService(db)
        self.progress_service = progress_service or ProgressService(db)

    def generate_report(self, learner_id: int) -> ReportResponse:
        """Build a read-only consolidated report for the specified learner."""
        profile = self.learner_service.get_profile(learner_id)
        progress = self.progress_service.get_progress(learner_id)

        target_role: ReportTargetRole | None = None
        recommended_courses = []
        if profile.target_role_id is not None:
            gap = self.skill_gap_service.get_skill_gap(learner_id)
            recommendations = self.recommendation_service.get_recommendations(learner_id)

            target_role = ReportTargetRole(
                role_id=gap.role_id,
                role_name=gap.role_name,
            )
            skill_summary = ReportSkillSummary(
                total_required_count=gap.total_required_count,
                matched_count=gap.matched_count,
                missing_count=gap.missing_count,
                skill_coverage_pct=gap.skill_coverage_pct,
                current_skills=profile.current_skills,
                matched_skills=gap.matched_skills,
                missing_skills=gap.missing_skills,
                extra_skills=gap.extra_skills,
            )
            recommended_courses = recommendations.recommended_courses
        else:
            skill_summary = ReportSkillSummary(
                total_required_count=0,
                matched_count=0,
                missing_count=0,
                skill_coverage_pct=0.0,
                current_skills=profile.current_skills,
                matched_skills=[],
                missing_skills=[],
                extra_skills=[],
            )

        return ReportResponse(
            generated_at=datetime.now(timezone.utc),
            learner=ReportLearnerInfo(
                learner_id=profile.learner_id,
                full_name=profile.full_name,
                email=profile.email,
                education_level=profile.education_level,
                bio=profile.bio,
            ),
            target_role=target_role,
            skill_summary=skill_summary,
            recommended_courses=recommended_courses,
            learning_progress=ReportLearningProgress(
                overall_completion_pct=progress.overall_completion_pct,
                tracked_courses=progress.items,
            ),
        )
