"""Read-only aggregation service for Module 5: Reports.

Owner: Praneesh
Top-level aggregator in the acyclic module dependency DAG
(SYSTEM_ARCHITECTURE.md Section 3.2):
    Reports -> Learner Profile, Skill Gap, Recommendation, Progress

Reuses outputs from Modules 1-4 directly with ZERO duplicated business logic.
"""

from datetime import datetime, timezone
from typing import Any, Optional, Protocol

from app.schemas.progress import ProgressListResponse
from app.schemas.report import (
    LearnerReportResponse,
    ReportLearnerInfo,
    ReportLearningProgress,
    ReportRecommendedCourse,
    ReportSkillItem,
    ReportSkillSummary,
    ReportTargetRole,
)


class LearnerServiceProtocol(Protocol):
    """Contract provided by Sudharsan's LearnerService."""

    def get_profile(self, learner_id: int) -> Any: ...


class SkillGapServiceProtocol(Protocol):
    """Contract provided by Selva's SkillGapService."""

    def analyze(self, learner_id: int) -> Any: ...


class RecommendationServiceProtocol(Protocol):
    """Contract provided by Sowmiya's RecommendationService."""

    def get_recommendations(self, learner_id: int) -> Any: ...


class ProgressServiceProtocol(Protocol):
    """Contract provided by Praneesh's ProgressService."""

    def get_progress(
        self,
        learner_id: int,
        target_role_course_ids: Optional[set[int]] = None,
        skill_coverage_pct: float = 0.0,
    ) -> ProgressListResponse: ...


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _to_skill_items(raw_items: Optional[list[Any]]) -> list[ReportSkillItem]:
    if not raw_items:
        return []
    result: list[ReportSkillItem] = []
    for item in raw_items:
        result.append(
            ReportSkillItem(
                skill_id=int(_get(item, "skill_id")),
                skill_name=str(_get(item, "skill_name", "")),
                acquired_source=_get(item, "acquired_source"),
            )
        )
    return result


class ReportService:
    """Assembles the consolidated read-only learner report from Modules 1-4."""

    def __init__(
        self,
        learner_service: LearnerServiceProtocol,
        skill_gap_service: SkillGapServiceProtocol,
        recommendation_service: RecommendationServiceProtocol,
        progress_service: ProgressServiceProtocol,
    ) -> None:
        self.learner_service = learner_service
        self.skill_gap_service = skill_gap_service
        self.recommendation_service = recommendation_service
        self.progress_service = progress_service

    def _safe_get_skill_gap(self, learner_id: int) -> Optional[Any]:
        """Fetch live skill gap analysis; return None if target role is not yet set."""
        try:
            return self.skill_gap_service.analyze(learner_id)
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "TARGET_ROLE_NOT_SET":
                return None
            raise

    def _safe_get_recommendations(self, learner_id: int) -> list[ReportRecommendedCourse]:
        """Fetch live recommendations; return empty list if target role is not yet set."""
        try:
            raw_rec = self.recommendation_service.get_recommendations(learner_id)
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code == "TARGET_ROLE_NOT_SET":
                return []
            raise

        courses_raw = _get(raw_rec, "recommended_courses", []) or []
        return [
            ReportRecommendedCourse(
                course_id=int(_get(course, "course_id")),
                title=str(_get(course, "title", "")),
                description=str(_get(course, "description", "")),
                difficulty_level=str(_get(course, "difficulty_level", "")),
                estimated_hours=float(_get(course, "estimated_hours", 0.0)),
                matched_missing_skills=_to_skill_items(
                    _get(course, "matched_missing_skills", [])
                ),
            )
            for course in courses_raw
        ]

    def generate_report(self, learner_id: int) -> LearnerReportResponse:
        """Build a live, read-only consolidated report matching SYSTEM_ARCHITECTURE.md §5.7."""
        profile = self.learner_service.get_profile(learner_id)
        target_role_id = _get(profile, "target_role_id")
        target_role_name = _get(profile, "target_role_name")
        current_skills = _to_skill_items(_get(profile, "current_skills", []))

        target_role: Optional[ReportTargetRole] = None
        if target_role_id is not None and target_role_name is not None:
            target_role = ReportTargetRole(
                role_id=int(target_role_id),
                role_name=str(target_role_name),
            )

        gap = self._safe_get_skill_gap(learner_id) if target_role is not None else None
        if gap is not None:
            skill_coverage_pct = float(_get(gap, "skill_coverage_pct", 0.0))
            total_required_count = int(_get(gap, "total_required_count", 0))
            matched_skills = _to_skill_items(_get(gap, "matched_skills", []))
            missing_skills = _to_skill_items(_get(gap, "missing_skills", []))
            extra_skills = _to_skill_items(_get(gap, "extra_skills", []))
            matched_count = int(_get(gap, "matched_count", len(matched_skills)))
            missing_count = int(_get(gap, "missing_count", len(missing_skills)))
        else:
            skill_coverage_pct = 0.0
            total_required_count = 0
            matched_skills = []
            missing_skills = []
            extra_skills = list(current_skills)
            matched_count = 0
            missing_count = 0

        recommended_courses = (
            self._safe_get_recommendations(learner_id) if target_role is not None else []
        )

        # Compute BR-05 overall completion using recommended + completed courses
        completed_course_ids = {
            int(cid) for cid in (_get(profile, "completed_course_ids", []) or [])
        }
        recommended_course_ids = {course.course_id for course in recommended_courses}
        target_role_course_ids = (
            recommended_course_ids | completed_course_ids
            if target_role is not None
            else None
        )

        progress = self.progress_service.get_progress(
            learner_id=learner_id,
            target_role_course_ids=target_role_course_ids,
            skill_coverage_pct=skill_coverage_pct,
        )

        return LearnerReportResponse(
            generated_at=datetime.now(timezone.utc),
            learner=ReportLearnerInfo(
                learner_id=int(_get(profile, "learner_id")),
                full_name=str(_get(profile, "full_name", "")),
                email=str(_get(profile, "email", "")),
                education_level=_get(profile, "education_level"),
            ),
            target_role=target_role,
            skill_summary=ReportSkillSummary(
                skill_coverage_pct=skill_coverage_pct,
                total_required_count=total_required_count,
                matched_count=matched_count,
                missing_count=missing_count,
                current_skills=current_skills,
                matched_skills=matched_skills,
                missing_skills=missing_skills,
                extra_skills=extra_skills,
            ),
            recommended_courses=recommended_courses,
            learning_progress=ReportLearningProgress(
                overall_completion_pct=progress.overall_completion_pct,
                completed_count=progress.completed_count,
                total_tracked_count=progress.total_tracked_count,
                tracked_courses=progress.items,
            ),
        )
