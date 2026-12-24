"""Unit and API tests for Module 4: Progress Tracking (Owner: Praneesh)."""

from collections.abc import Generator
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.security import create_access_token, hash_password
from app.models.catalog import Course, CourseSkill, JobRole, RoleSkill, Skill
from app.models.learner import Learner, LearnerSkill
from app.models.progress import Assessment, CourseProgress
from app.repositories.progress_repository import ProgressRepository
from app.routers.progress_router import router as progress_router
from app.schemas.progress import ProgressUpdateRequest, CourseStatus
from app.services.progress_service import ProgressService, calculate_overall_completion_pct


def _make_progress_client(db_session: Session) -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(progress_router, prefix=settings.API_V1_PREFIX)

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def _auth(learner: Learner) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(learner.learner_id)}"}


@pytest.fixture()
def progress_env(db_session: Session, seeded_catalog: dict[str, object]) -> dict[str, object]:
    """Extend seeded_catalog with a Power BI course and a Data Analyst learner."""
    power_bi: Skill = seeded_catalog["skills"]["Power BI"]  # type: ignore[index]
    stats: Skill = seeded_catalog["skills"]["Statistics"]  # type: ignore[index]
    python: Skill = seeded_catalog["skills"]["Python"]  # type: ignore[index]
    sql: Skill = seeded_catalog["skills"]["SQL"]  # type: ignore[index]
    data_analyst: JobRole = seeded_catalog["roles"]["Data Analyst"]  # type: ignore[index]

    power_bi_course = Course(
        title="Power BI Dashboards",
        description="Build interactive dashboards in Power BI.",
        difficulty_level="Intermediate",
        estimated_hours=10.0,
    )
    db_session.add(power_bi_course)
    db_session.flush()
    db_session.add(
        CourseSkill(course_id=power_bi_course.course_id, skill_id=power_bi.skill_id)
    )

    learner = Learner(
        full_name="Ananya",
        email="ananya.progress@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=data_analyst.role_id,
    )
    other = Learner(
        full_name="Karthik",
        email="karthik.progress@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=data_analyst.role_id,
    )
    db_session.add_all([learner, other])
    db_session.flush()

    db_session.add_all(
        [
            LearnerSkill(learner_id=learner.learner_id, skill_id=python.skill_id),
            LearnerSkill(learner_id=learner.learner_id, skill_id=sql.skill_id),
        ]
    )
    db_session.commit()

    return {
        "learner": learner,
        "other": other,
        "stats_course": seeded_catalog["courses"]["Applied Statistics Fundamentals"],  # type: ignore[index]
        "power_bi_course": power_bi_course,
        "stats_skill": stats,
        "power_bi_skill": power_bi,
        "python_skill": python,
        "sql_skill": sql,
        "data_analyst": data_analyst,
    }


def test_create_and_update_progress_statuses(db_session: Session, progress_env: dict[str, object]) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    url = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress/{course.course_id}"

    # Create as Not Started -> progress_pct forced to 0
    res = client.put(url, headers=_auth(learner), json={"status": "Not Started", "progress_pct": 40})
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "Not Started"
    assert res.json()["progress_pct"] == 0

    # Transition to In Progress without pct -> defaults to 50
    res = client.put(url, headers=_auth(learner), json={"status": "In Progress"})
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "In Progress"
    assert res.json()["progress_pct"] == 50

    # Update In Progress with valid explicit pct
    res = client.put(url, headers=_auth(learner), json={"status": "In Progress", "progress_pct": 75})
    assert res.status_code == 200, res.text
    assert res.json()["progress_pct"] == 75

    # Omitting pct while already In Progress preserves existing pct (75)
    res = client.put(url, headers=_auth(learner), json={"status": "In Progress"})
    assert res.status_code == 200, res.text
    assert res.json()["progress_pct"] == 75

    # Reset back to Not Started -> forces 0
    res = client.put(url, headers=_auth(learner), json={"status": "Not Started"})
    assert res.status_code == 200, res.text
    assert res.json()["progress_pct"] == 0


@pytest.mark.parametrize("bad_pct", [0, 100])
def test_in_progress_percentage_boundaries_rejected(
    db_session: Session, progress_env: dict[str, object], bad_pct: int
) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    url = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress/{course.course_id}"

    res = client.put(url, headers=_auth(learner), json={"status": "In Progress", "progress_pct": bad_pct})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "INVALID_PROGRESS_PCT"


@pytest.mark.parametrize("invalid_score", [-1, 101])
def test_invalid_assessment_scores_rejected(
    db_session: Session, progress_env: dict[str, object], invalid_score: int
) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    url = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress/{course.course_id}/assessment"

    res = client.put(url, headers=_auth(learner), json={"score": invalid_score})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_completion_requires_passing_score(db_session: Session, progress_env: dict[str, object]) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    base = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress/{course.course_id}"

    # Missing score
    res = client.put(base, headers=_auth(learner), json={"status": "Completed"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "PASSING_SCORE_REQUIRED"

    # Score below 60
    score_res = client.put(f"{base}/assessment", headers=_auth(learner), json={"score": 59})
    assert score_res.status_code == 200, score_res.text

    res = client.put(base, headers=_auth(learner), json={"status": "Completed"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "PASSING_SCORE_REQUIRED"


def test_complete_course_syncs_skills_and_prevents_duplicates(
    db_session: Session, progress_env: dict[str, object]
) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    stats_skill: Skill = progress_env["stats_skill"]  # type: ignore[assignment]
    base = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress/{course.course_id}"

    # Record passing score 82
    res = client.put(f"{base}/assessment", headers=_auth(learner), json={"score": 82})
    assert res.status_code == 200, res.text
    assert res.json()["score"] == 82

    # Mark Completed
    res = client.put(base, headers=_auth(learner), json={"status": "Completed"})
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "Completed"
    assert body["progress_pct"] == 100
    assert body["assessment_score"] == 82
    assert body["completed_at"] is not None

    # Verify mapped skill added with acquired_source='CourseCompletion'
    learner_skills = list(
        db_session.execute(
            select(LearnerSkill).where(
                LearnerSkill.learner_id == learner.learner_id,
                LearnerSkill.skill_id == stats_skill.skill_id,
            )
        ).scalars().all()
    )
    assert len(learner_skills) == 1
    assert learner_skills[0].acquired_source == "CourseCompletion"

    # Re-completing does not create duplicate LearnerSkill
    res = client.put(base, headers=_auth(learner), json={"status": "Completed"})
    assert res.status_code == 200, res.text
    learner_skills_after = list(
        db_session.execute(
            select(LearnerSkill).where(
                LearnerSkill.learner_id == learner.learner_id,
                LearnerSkill.skill_id == stats_skill.skill_id,
            )
        ).scalars().all()
    )
    assert len(learner_skills_after) == 1

    # Lowering completed course score below 60 is rejected
    bad_score = client.put(f"{base}/assessment", headers=_auth(learner), json={"score": 50})
    assert bad_score.status_code == 400
    assert bad_score.json()["error"]["code"] == "PASSING_SCORE_REQUIRED"

    # CompletedCoursesProvider protocol compatibility for RecommendationService
    assert ProgressRepository(db_session).get_completed_course_ids(learner.learner_id) == [
        course.course_id
    ]


def test_transaction_rollback_on_skill_sync_failure(
    db_session: Session, progress_env: dict[str, object]
) -> None:
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    service = ProgressService(db_session)

    # Pre-create progress and passing assessment
    progress = CourseProgress(
        learner_id=learner.learner_id,
        course_id=course.course_id,
        status="In Progress",
        progress_pct=50,
    )
    db_session.add(progress)
    db_session.flush()
    db_session.add(Assessment(progress_id=progress.progress_id, score=85))
    db_session.commit()

    with patch.object(service.repo, "sync_course_skills", side_effect=RuntimeError("sync failed")):
        with pytest.raises(RuntimeError, match="sync failed"):
            service.update_progress(
                learner.learner_id,
                course.course_id,
                ProgressUpdateRequest(status=CourseStatus.COMPLETED),
            )

    db_session.expire_all()
    reloaded = db_session.get(CourseProgress, progress.progress_id)
    assert reloaded is not None
    assert reloaded.status == "In Progress"
    assert reloaded.progress_pct == 50
    assert reloaded.completed_at is None


def test_overall_completion_formula_and_rounding() -> None:
    assert calculate_overall_completion_pct(0, 0, skill_coverage_100=False) == 0.0
    assert calculate_overall_completion_pct(0, 0, skill_coverage_100=True) == 100.0
    assert calculate_overall_completion_pct(1, 1) == 50.0
    assert calculate_overall_completion_pct(2, 1) == 66.67
    assert calculate_overall_completion_pct(1, 31) == 3.13


def test_get_progress_updates_overall_completion_and_enforces_auth(
    db_session: Session, progress_env: dict[str, object]
) -> None:
    client = _make_progress_client(db_session)
    learner: Learner = progress_env["learner"]  # type: ignore[assignment]
    other: Learner = progress_env["other"]  # type: ignore[assignment]
    stats_course: Course = progress_env["stats_course"]  # type: ignore[assignment]
    power_bi_course: Course = progress_env["power_bi_course"]  # type: ignore[assignment]

    list_url = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/progress"

    # Unauthorized & Forbidden checks
    assert client.get(list_url).status_code == 401
    assert client.get(list_url, headers=_auth(other)).status_code == 403

    # Initially 0% (0 completed / 2 recommended)
    res = client.get(list_url, headers=_auth(learner))
    assert res.status_code == 200, res.text
    assert res.json()["overall_completion_pct"] == 0.0
    assert res.json()["items"] == []

    # Complete 1 of 2 target-role courses -> 50.0%
    base_stats = f"{list_url}/{stats_course.course_id}"
    client.put(f"{base_stats}/assessment", headers=_auth(learner), json={"score": 82})
    client.put(base_stats, headers=_auth(learner), json={"status": "Completed"})

    res = client.get(list_url, headers=_auth(learner))
    assert res.status_code == 200
    assert res.json()["overall_completion_pct"] == 50.0
    assert len(res.json()["items"]) == 1

    # Complete second course -> 100.0%
    base_pbi = f"{list_url}/{power_bi_course.course_id}"
    client.put(f"{base_pbi}/assessment", headers=_auth(learner), json={"score": 90})
    client.put(base_pbi, headers=_auth(learner), json={"status": "Completed"})

    res = client.get(list_url, headers=_auth(learner))
    assert res.status_code == 200
    assert res.json()["overall_completion_pct"] == 100.0
    assert len(res.json()["items"]) == 2
