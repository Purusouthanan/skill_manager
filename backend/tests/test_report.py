"""Unit tests for Module 5: Reports.

Owner: Praneesh
Verifies numerical consistency between Modules 1-4 and the consolidated
read-only report across 0% (no role / no skills), partial, and 100% learners.
"""

from pathlib import Path
import sys
from typing import Optional

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.schemas.progress import CourseStatus
from app.services.progress_service import ProgressDomainError, ProgressService
from app.services.report_service import ReportService
from tests.test_progress import (
    InMemoryCatalogRepository,
    InMemoryLearnerRepository,
    InMemoryProgressRepository,
)


class FakeLearnerService:
    def __init__(self, profiles: dict[int, dict]) -> None:
        self.profiles = profiles

    def get_profile(self, learner_id: int) -> dict:
        return self.profiles[learner_id]


class FakeSkillGapService:
    def __init__(self, gaps: dict[int, dict | None]) -> None:
        self.gaps = gaps

    def analyze(self, learner_id: int) -> dict:
        gap = self.gaps.get(learner_id)
        if gap is None:
            raise ProgressDomainError(
                status_code=400,
                code="TARGET_ROLE_NOT_SET",
                message="Please select a target role first.",
            )
        return gap


class FakeRecommendationService:
    def __init__(self, recommendations: dict[int, dict]) -> None:
        self.recommendations = recommendations

    def get_recommendations(self, learner_id: int) -> dict:
        return self.recommendations.get(learner_id, {"recommended_courses": []})


def _setup_progress_service() -> ProgressService:
    return ProgressService(
        progress_repo=InMemoryProgressRepository(),
        catalog_repo=InMemoryCatalogRepository(),
        learner_repo=InMemoryLearnerRepository(),
    )


def test_report_for_new_learner_without_target_role() -> None:
    progress_service = _setup_progress_service()
    report_service = ReportService(
        learner_service=FakeLearnerService(
            {
                1: {
                    "learner_id": 1,
                    "full_name": "New Learner",
                    "email": "new@example.com",
                    "education_level": "B.E. CSE",
                    "target_role_id": None,
                    "target_role_name": None,
                    "current_skills": [],
                    "completed_course_ids": [],
                }
            }
        ),
        skill_gap_service=FakeSkillGapService({1: None}),
        recommendation_service=FakeRecommendationService({}),
        progress_service=progress_service,
    )

    report = report_service.generate_report(1)
    assert report.learner.full_name == "New Learner"
    assert report.target_role is None
    assert report.skill_summary.skill_coverage_pct == 0.0
    assert report.skill_summary.matched_count == 0
    assert report.skill_summary.missing_count == 0
    assert report.recommended_courses == []
    assert report.learning_progress.overall_completion_pct == 0.0
    assert report.generated_at is not None


def test_report_for_partial_coverage_matches_reference_scenario() -> None:
    progress_service = _setup_progress_service()
    progress_service.upsert_assessment(1, 10, 82)
    progress_service.update_progress(1, 10, CourseStatus.COMPLETED)

    report_service = ReportService(
        learner_service=FakeLearnerService(
            {
                1: {
                    "learner_id": 1,
                    "full_name": "Ananya",
                    "email": "ananya@example.com",
                    "education_level": "Final Year CS",
                    "target_role_id": 1,
                    "target_role_name": "Data Analyst",
                    "current_skills": [
                        {"skill_id": 1, "skill_name": "Python", "acquired_source": "Manual"},
                        {"skill_id": 2, "skill_name": "SQL", "acquired_source": "Manual"},
                        {"skill_id": 3, "skill_name": "Statistics", "acquired_source": "CourseCompletion"},
                    ],
                    "completed_course_ids": [10],
                }
            }
        ),
        skill_gap_service=FakeSkillGapService(
            {
                1: {
                    "learner_id": 1,
                    "role_id": 1,
                    "role_name": "Data Analyst",
                    "total_required_count": 4,
                    "matched_count": 3,
                    "missing_count": 1,
                    "skill_coverage_pct": 75.00,
                    "matched_skills": [
                        {"skill_id": 1, "skill_name": "Python"},
                        {"skill_id": 2, "skill_name": "SQL"},
                        {"skill_id": 3, "skill_name": "Statistics"},
                    ],
                    "missing_skills": [{"skill_id": 4, "skill_name": "Power BI"}],
                    "extra_skills": [],
                }
            }
        ),
        recommendation_service=FakeRecommendationService(
            {
                1: {
                    "recommended_courses": [
                        {
                            "course_id": 11,
                            "title": "Power BI Dashboards",
                            "description": "Interactive BI reporting.",
                            "difficulty_level": "Intermediate",
                            "estimated_hours": 10.5,
                            "matched_missing_skills": [
                                {"skill_id": 4, "skill_name": "Power BI"}
                            ],
                        }
                    ]
                }
            }
        ),
        progress_service=progress_service,
    )

    report = report_service.generate_report(1)
    assert report.target_role is not None
    assert report.target_role.role_name == "Data Analyst"
    assert report.skill_summary.skill_coverage_pct == 75.00
    assert report.skill_summary.matched_count == 3
    assert report.skill_summary.missing_count == 1
    assert len(report.recommended_courses) == 1
    assert report.recommended_courses[0].course_id == 11
    # 1 completed (course 10) out of 2 total target courses (10 + 11) = 50.00%
    assert report.learning_progress.overall_completion_pct == 50.00
    assert report.learning_progress.completed_count == 1
    assert report.learning_progress.tracked_courses[0].assessment_score == 82


def test_report_for_100_percent_coverage_learner() -> None:
    progress_service = _setup_progress_service()
    report_service = ReportService(
        learner_service=FakeLearnerService(
            {
                1: {
                    "learner_id": 1,
                    "full_name": "Karthik",
                    "email": "karthik@example.com",
                    "target_role_id": 1,
                    "target_role_name": "Data Analyst",
                    "current_skills": [
                        {"skill_id": 1, "skill_name": "Python"},
                        {"skill_id": 2, "skill_name": "SQL"},
                        {"skill_id": 3, "skill_name": "Statistics"},
                        {"skill_id": 4, "skill_name": "Power BI"},
                    ],
                    "completed_course_ids": [],
                }
            }
        ),
        skill_gap_service=FakeSkillGapService(
            {
                1: {
                    "total_required_count": 4,
                    "matched_count": 4,
                    "missing_count": 0,
                    "skill_coverage_pct": 100.00,
                    "matched_skills": [
                        {"skill_id": 1, "skill_name": "Python"},
                        {"skill_id": 2, "skill_name": "SQL"},
                        {"skill_id": 3, "skill_name": "Statistics"},
                        {"skill_id": 4, "skill_name": "Power BI"},
                    ],
                    "missing_skills": [],
                    "extra_skills": [],
                }
            }
        ),
        recommendation_service=FakeRecommendationService(
            {1: {"recommended_courses": []}}
        ),
        progress_service=progress_service,
    )

    report = report_service.generate_report(1)
    assert report.skill_summary.skill_coverage_pct == 100.00
    assert report.skill_summary.missing_skills == []
    assert report.recommended_courses == []
    # BR-05 edge case: 0 courses to track + 100% coverage -> 100.00%
    assert report.learning_progress.overall_completion_pct == 100.00
