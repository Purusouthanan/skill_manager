"""Unit and API tests for Module 5: Reports (Owner: Praneesh)."""

from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers
from app.core.security import create_access_token, hash_password
from app.models.catalog import Course, CourseSkill, JobRole, Skill
from app.models.learner import Learner, LearnerSkill
from app.models.progress import Assessment, CourseProgress
from app.routers.report_router import router as report_router
from app.schemas.progress import CourseStatus, ProgressUpdateRequest, AssessmentUpdateRequest
from app.services.progress_service import ProgressService


def _make_report_client(db_session: Session) -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(report_router, prefix=settings.API_V1_PREFIX)

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app)


def _auth(learner: Learner) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(learner.learner_id)}"}


def _row_counts(db_session: Session) -> dict[str, int]:
    return {
        "learners": db_session.scalar(select(func.count()).select_from(Learner)) or 0,
        "learner_skills": db_session.scalar(select(func.count()).select_from(LearnerSkill)) or 0,
        "course_progress": db_session.scalar(select(func.count()).select_from(CourseProgress)) or 0,
        "assessments": db_session.scalar(select(func.count()).select_from(Assessment)) or 0,
    }


@pytest.fixture()
def report_env(db_session: Session, seeded_catalog: dict[str, object]) -> dict[str, object]:
    power_bi: Skill = seeded_catalog["skills"]["Power BI"]  # type: ignore[index]
    stats: Skill = seeded_catalog["skills"]["Statistics"]  # type: ignore[index]
    python: Skill = seeded_catalog["skills"]["Python"]  # type: ignore[index]
    sql: Skill = seeded_catalog["skills"]["SQL"]  # type: ignore[index]
    data_analyst: JobRole = seeded_catalog["roles"]["Data Analyst"]  # type: ignore[index]
    backend_dev: JobRole = seeded_catalog["roles"]["Backend Developer"]  # type: ignore[index]

    power_bi_course = Course(
        title="Power BI Essentials",
        description="Dashboards and DAX fundamentals.",
        difficulty_level="Beginner",
        estimated_hours=8.0,
    )
    db_session.add(power_bi_course)
    db_session.flush()
    db_session.add(
        CourseSkill(course_id=power_bi_course.course_id, skill_id=power_bi.skill_id)
    )
    db_session.commit()

    return {
        "skills": {"Python": python, "SQL": sql, "Statistics": stats, "Power BI": power_bi},
        "roles": {"Data Analyst": data_analyst, "Backend Developer": backend_dev},
        "courses": {
            "stats": seeded_catalog["courses"]["Applied Statistics Fundamentals"],  # type: ignore[index]
            "power_bi": power_bi_course,
        },
    }


def test_new_learner_without_target_role(db_session: Session, report_env: dict[str, object]) -> None:
    learner = Learner(
        full_name="New Student",
        email="new@example.com",
        password_hash=hash_password("StrongPass123"),
    )
    db_session.add(learner)
    db_session.commit()

    client = _make_report_client(db_session)
    res = client.get(
        f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/report",
        headers=_auth(learner),
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["generated_at"] is not None
    assert body["learner"]["full_name"] == "New Student"
    assert body["target_role"] is None
    assert body["skill_summary"]["skill_coverage_pct"] == 0.0
    assert body["skill_summary"]["current_skills"] == []
    assert body["recommended_courses"] == []
    assert body["learning_progress"]["overall_completion_pct"] == 0.0
    assert body["learning_progress"]["tracked_courses"] == []


def test_partial_coverage_and_read_only_guarantee(
    db_session: Session, report_env: dict[str, object]
) -> None:
    skills = report_env["skills"]
    roles = report_env["roles"]
    learner = Learner(
        full_name="Ananya",
        email="ananya.report@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=roles["Data Analyst"].role_id,  # type: ignore[index]
    )
    db_session.add(learner)
    db_session.flush()
    db_session.add_all(
        [
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["Python"].skill_id),  # type: ignore[index]
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["SQL"].skill_id),  # type: ignore[index]
        ]
    )
    db_session.commit()

    before = _row_counts(db_session)
    client = _make_report_client(db_session)
    res = client.get(
        f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/report",
        headers=_auth(learner),
    )
    after = _row_counts(db_session)

    assert res.status_code == 200, res.text
    assert before == after  # strictly read-only

    body = res.json()
    assert body["target_role"]["role_name"] == "Data Analyst"
    assert body["skill_summary"]["skill_coverage_pct"] == 50.0
    assert body["skill_summary"]["matched_count"] == 2
    assert body["skill_summary"]["missing_count"] == 2
    assert len(body["recommended_courses"]) == 2
    assert body["learning_progress"]["overall_completion_pct"] == 0.0
    assert body["learning_progress"]["tracked_courses"] == []


def test_completed_course_reflected_in_report(
    db_session: Session, report_env: dict[str, object]
) -> None:
    skills = report_env["skills"]
    roles = report_env["roles"]
    stats_course: Course = report_env["courses"]["stats"]  # type: ignore[index]

    learner = Learner(
        full_name="Ananya",
        email="ananya.complete@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=roles["Data Analyst"].role_id,  # type: ignore[index]
    )
    db_session.add(learner)
    db_session.flush()
    db_session.add_all(
        [
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["Python"].skill_id),  # type: ignore[index]
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["SQL"].skill_id),  # type: ignore[index]
        ]
    )
    db_session.commit()

    progress_service = ProgressService(db_session)
    progress_service.update_assessment(
        learner.learner_id, stats_course.course_id, AssessmentUpdateRequest(score=82)
    )
    progress_service.update_progress(
        learner.learner_id,
        stats_course.course_id,
        ProgressUpdateRequest(status=CourseStatus.COMPLETED),
    )

    client = _make_report_client(db_session)
    res = client.get(
        f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/report",
        headers=_auth(learner),
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["skill_summary"]["skill_coverage_pct"] == 75.0
    assert len(body["recommended_courses"]) == 1
    assert body["learning_progress"]["overall_completion_pct"] == 50.0
    tracked = body["learning_progress"]["tracked_courses"]
    assert len(tracked) == 1
    assert tracked[0]["status"] == "Completed"
    assert tracked[0]["assessment_score"] == 82


def test_full_skill_coverage_report(db_session: Session, report_env: dict[str, object]) -> None:
    skills = report_env["skills"]
    roles = report_env["roles"]

    learner = Learner(
        full_name="Karthik",
        email="karthik.full@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=roles["Backend Developer"].role_id,  # type: ignore[index]
    )
    db_session.add(learner)
    db_session.flush()
    db_session.add_all(
        [
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["Python"].skill_id),  # type: ignore[index]
            LearnerSkill(learner_id=learner.learner_id, skill_id=skills["SQL"].skill_id),  # type: ignore[index]
        ]
    )
    db_session.commit()

    client = _make_report_client(db_session)
    res = client.get(
        f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/report",
        headers=_auth(learner),
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["skill_summary"]["skill_coverage_pct"] == 100.0
    assert body["skill_summary"]["missing_skills"] == []
    assert body["recommended_courses"] == []
    assert body["learning_progress"]["overall_completion_pct"] == 100.0


def test_unauthorized_report_access(db_session: Session, report_env: dict[str, object]) -> None:
    learner = Learner(
        full_name="Owner",
        email="owner@example.com",
        password_hash=hash_password("StrongPass123"),
    )
    other = Learner(
        full_name="Other",
        email="other@example.com",
        password_hash=hash_password("StrongPass123"),
    )
    db_session.add_all([learner, other])
    db_session.commit()

    client = _make_report_client(db_session)
    url = f"{settings.API_V1_PREFIX}/learners/{learner.learner_id}/report"

    assert client.get(url).status_code == 401
    assert client.get(url, headers=_auth(other)).status_code == 403
