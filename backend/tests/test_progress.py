"""Unit tests for Module 4: Progress Tracking.

Owner: Praneesh
Tests BR-05, BR-06, BR-07, BR-08, BR-09, BR-12 and Pydantic validation rules.
Uses in-memory protocol doubles so these tests run standalone prior to
upstream teammate merges (core/, learner/, catalog/).
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Optional

import pytest
from pydantic import ValidationError

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.schemas.progress import (
    AssessmentUpsertRequest,
    CourseStatus,
    ProgressUpdateRequest,
)
from app.services.progress_service import (
    ProgressDomainError,
    ProgressService,
    calculate_overall_completion_pct,
    round_half_up_2dp,
)


@dataclass
class FakeAssessment:
    assessment_id: int
    progress_id: int
    score: int
    recorded_at: datetime
    updated_at: datetime


@dataclass
class FakeCourseProgress:
    progress_id: int
    learner_id: int
    course_id: int
    status: str
    progress_pct: int
    completed_at: Optional[datetime]
    updated_at: datetime
    assessment: Optional[FakeAssessment] = None


class InMemoryProgressRepository:
    def __init__(self) -> None:
        self._records: dict[tuple[int, int], FakeCourseProgress] = {}
        self._assessments: dict[int, FakeAssessment] = {}
        self._next_progress_id = 1
        self._next_assessment_id = 1
        self.committed = 0
        self.rolled_back = 0

    def get_by_learner_and_course(
        self, learner_id: int, course_id: int
    ) -> Optional[FakeCourseProgress]:
        return self._records.get((learner_id, course_id))

    def list_by_learner(self, learner_id: int) -> list[FakeCourseProgress]:
        return [r for (lid, _), r in self._records.items() if lid == learner_id]

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        return sorted(
            r.course_id
            for (lid, _), r in self._records.items()
            if lid == learner_id and r.status == "Completed"
        )

    def create_progress(
        self,
        learner_id: int,
        course_id: int,
        status: str = "Not Started",
        progress_pct: int = 0,
        completed_at: Optional[datetime] = None,
    ) -> FakeCourseProgress:
        record = FakeCourseProgress(
            progress_id=self._next_progress_id,
            learner_id=learner_id,
            course_id=course_id,
            status=status,
            progress_pct=progress_pct,
            completed_at=completed_at,
            updated_at=datetime.now(timezone.utc),
        )
        self._next_progress_id += 1
        self._records[(learner_id, course_id)] = record
        return record

    def update_progress(
        self,
        record: FakeCourseProgress,
        status: str,
        progress_pct: int,
        completed_at: Optional[datetime],
    ) -> FakeCourseProgress:
        record.status = status
        record.progress_pct = progress_pct
        record.completed_at = completed_at
        record.updated_at = datetime.now(timezone.utc)
        return record

    def upsert_assessment(self, progress_id: int, score: int) -> FakeAssessment:
        now = datetime.now(timezone.utc)
        existing = self._assessments.get(progress_id)
        if existing is None:
            existing = FakeAssessment(
                assessment_id=self._next_assessment_id,
                progress_id=progress_id,
                score=score,
                recorded_at=now,
                updated_at=now,
            )
            self._next_assessment_id += 1
            self._assessments[progress_id] = existing
            for rec in self._records.values():
                if rec.progress_id == progress_id:
                    rec.assessment = existing
        else:
            existing.score = score
            existing.updated_at = now
        return existing

    def commit(self) -> None:
        self.committed += 1

    def rollback(self) -> None:
        self.rolled_back += 1

    def refresh(self, instance: object) -> None:
        return None


class InMemoryCatalogRepository:
    def __init__(self) -> None:
        self.courses: dict[int, dict] = {
            10: {
                "course_id": 10,
                "title": "Applied Statistics Fundamentals",
                "description": "Core probability and descriptive statistics.",
                "difficulty_level": "Beginner",
                "estimated_hours": 12.0,
                "mapped_skills": [{"skill_id": 3, "skill_name": "Statistics"}],
            },
            11: {
                "course_id": 11,
                "title": "Power BI Dashboards",
                "description": "Interactive business intelligence reporting.",
                "difficulty_level": "Intermediate",
                "estimated_hours": 10.5,
                "mapped_skills": [{"skill_id": 4, "skill_name": "Power BI"}],
            },
            12: {
                "course_id": 12,
                "title": "Analytics Capstone",
                "description": "Covers both Statistics and Power BI.",
                "difficulty_level": "Advanced",
                "estimated_hours": 18.0,
                "mapped_skills": [
                    {"skill_id": 3, "skill_name": "Statistics"},
                    {"skill_id": 4, "skill_name": "Power BI"},
                ],
            },
        }

    def get_course_by_id(self, course_id: int) -> Optional[dict]:
        return self.courses.get(course_id)

    def list_courses_by_ids(self, course_ids: list[int]) -> list[dict]:
        return [self.courses[cid] for cid in course_ids if cid in self.courses]


@dataclass
class FakeLearner:
    learner_id: int
    full_name: str
    email: str
    skills: dict[int, str] = field(default_factory=dict)


class InMemoryLearnerRepository:
    def __init__(self, fail_on_sync: bool = False) -> None:
        self.learners: dict[int, FakeLearner] = {
            1: FakeLearner(
                learner_id=1,
                full_name="Ananya",
                email="ananya@example.com",
                skills={1: "Manual", 2: "Manual"},
            )
        }
        self.synced_calls: list[tuple[int, int, str]] = []
        self.fail_on_sync = fail_on_sync

    def get_by_id(self, learner_id: int) -> Optional[FakeLearner]:
        return self.learners.get(learner_id)

    def add_skill(
        self,
        learner_id: int,
        skill_id: int,
        acquired_source: str = "CourseCompletion",
    ) -> None:
        if self.fail_on_sync:
            raise RuntimeError("Simulated sync failure")
        learner = self.learners[learner_id]
        self.synced_calls.append((learner_id, skill_id, acquired_source))
        # Idempotent insert (BR-03)
        if skill_id not in learner.skills:
            learner.skills[skill_id] = acquired_source


def _make_service(
    fail_on_sync: bool = False,
) -> tuple[ProgressService, InMemoryProgressRepository, InMemoryLearnerRepository]:
    progress_repo = InMemoryProgressRepository()
    catalog_repo = InMemoryCatalogRepository()
    learner_repo = InMemoryLearnerRepository(fail_on_sync=fail_on_sync)
    return ProgressService(progress_repo, catalog_repo, learner_repo), progress_repo, learner_repo


# --- Schema Validation (BR-06, BR-08) ---


def test_assessment_schema_rejects_out_of_range_scores() -> None:
    with pytest.raises(ValidationError):
        AssessmentUpsertRequest(score=-1)
    with pytest.raises(ValidationError):
        AssessmentUpsertRequest(score=101)
    assert AssessmentUpsertRequest(score=0).score == 0
    assert AssessmentUpsertRequest(score=100).score == 100


def test_progress_schema_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        ProgressUpdateRequest(status="Finished")  # type: ignore[arg-type]


# --- Formula & Rounding (BR-05, BR-12) ---


def test_round_half_up_2dp() -> None:
    assert round_half_up_2dp(66.6666) == 66.67
    assert round_half_up_2dp(50) == 50.0
    assert round_half_up_2dp(12.345) == 12.35


def test_overall_completion_pct_formula_and_edge_cases() -> None:
    assert calculate_overall_completion_pct(2, 3) == 66.67
    assert calculate_overall_completion_pct(1, 2) == 50.0
    assert calculate_overall_completion_pct(0, 2) == 0.0
    assert calculate_overall_completion_pct(0, 0, skill_coverage_pct=100.0) == 100.0
    assert calculate_overall_completion_pct(0, 0, skill_coverage_pct=50.0) == 0.0


# --- Status & Score Rules (BR-07, BR-08) ---


def test_not_started_sets_progress_to_zero() -> None:
    service, _, _ = _make_service()
    res = service.update_progress(1, 10, CourseStatus.NOT_STARTED, progress_pct=75)
    assert res.status == CourseStatus.NOT_STARTED
    assert res.progress_pct == 0
    assert res.completed_at is None


def test_in_progress_defaults_to_50_and_validates_range() -> None:
    service, _, _ = _make_service()
    res = service.update_progress(1, 10, CourseStatus.IN_PROGRESS)
    assert res.status == CourseStatus.IN_PROGRESS
    assert res.progress_pct == 50

    res2 = service.update_progress(1, 10, CourseStatus.IN_PROGRESS, progress_pct=72)
    assert res2.progress_pct == 72

    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 10, CourseStatus.IN_PROGRESS, progress_pct=0)
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "INVALID_PROGRESS_RANGE"

    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 10, CourseStatus.IN_PROGRESS, progress_pct=100)
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "INVALID_PROGRESS_RANGE"


def test_complete_without_passing_score_rejected() -> None:
    service, _, learner_repo = _make_service()

    # No assessment recorded yet
    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 10, CourseStatus.COMPLETED)
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "PASSING_SCORE_REQUIRED"

    # Failing score (< 60)
    service.upsert_assessment(1, 10, 59)
    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 10, CourseStatus.COMPLETED)
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "PASSING_SCORE_REQUIRED"
    assert 3 not in learner_repo.learners[1].skills


def test_complete_with_passing_score_syncs_skills_and_sets_timestamp() -> None:
    service, progress_repo, learner_repo = _make_service()

    service.upsert_assessment(1, 10, 82)
    res = service.update_progress(1, 10, CourseStatus.COMPLETED)

    assert res.status == CourseStatus.COMPLETED
    assert res.progress_pct == 100
    assert res.assessment_score == 82
    assert res.completed_at is not None
    assert learner_repo.learners[1].skills[3] == "CourseCompletion"
    assert progress_repo.get_completed_course_ids(1) == [10]


def test_completed_course_cannot_revert_or_drop_below_60() -> None:
    service, _, _ = _make_service()
    service.upsert_assessment(1, 10, 75)
    service.update_progress(1, 10, CourseStatus.COMPLETED)

    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 10, CourseStatus.IN_PROGRESS, progress_pct=40)
    assert exc_info.value.code == "INVALID_STATUS_TRANSITION"

    with pytest.raises(ProgressDomainError) as exc_info:
        service.upsert_assessment(1, 10, 55)
    assert exc_info.value.code == "PASSING_SCORE_REQUIRED"

    # Updating score >= 60 is permitted
    updated = service.upsert_assessment(1, 10, 91)
    assert updated.score == 91


def test_multi_skill_completion_syncs_all_skills_and_rolls_back_on_failure() -> None:
    service, progress_repo, learner_repo = _make_service(fail_on_sync=False)
    service.upsert_assessment(1, 12, 88)
    service.update_progress(1, 12, CourseStatus.COMPLETED)
    assert 3 in learner_repo.learners[1].skills
    assert 4 in learner_repo.learners[1].skills

    # Verify rollback on sync error
    failing_service, failing_repo, _ = _make_service(fail_on_sync=True)
    failing_service.upsert_assessment(1, 10, 80)
    with pytest.raises(RuntimeError, match="Simulated sync failure"):
        failing_service.update_progress(1, 10, CourseStatus.COMPLETED)
    assert failing_repo.rolled_back == 1


def test_missing_learner_or_course_returns_404() -> None:
    service, _, _ = _make_service()
    with pytest.raises(ProgressDomainError) as exc_info:
        service.get_progress(999)
    assert exc_info.value.status_code == 404

    with pytest.raises(ProgressDomainError) as exc_info:
        service.update_progress(1, 999, CourseStatus.IN_PROGRESS)
    assert exc_info.value.status_code == 404
