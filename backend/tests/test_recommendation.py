"""Unit and API tests for Module 3: Learning Recommendation (Owner: Sowmiya)."""

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import (
    BadRequestException,
    NotFoundException,
    register_exception_handlers,
)
from app.core.security import create_access_token, hash_password
from app.models.catalog import Course, CourseSkill, JobRole, RoleSkill, Skill
from app.models.learner import Learner, LearnerSkill
from app.repositories.course_repository import CourseRepository
from app.routers.recommendation_router import (
    get_recommendation_service,
    router as recommendation_router,
)
from app.schemas.recommendation import DifficultyLevel
from app.services.recommendation_service import RecommendationService
from app.services.skill_gap_service import SkillGapService


class FakeSkillGapService:
    """Mock implementation of Selva's SkillGapService for isolated testing."""

    def __init__(self, payload_by_learner: dict[int, Any] | Exception) -> None:
        self.payload_by_learner = payload_by_learner

    def get_skill_gap(self, learner_id: int) -> Any:
        if isinstance(self.payload_by_learner, Exception):
            raise self.payload_by_learner
        if learner_id not in self.payload_by_learner:
            raise NotFoundException(message=f"Learner {learner_id} was not found.")
        return self.payload_by_learner[learner_id]


class FakeProgressRepository:
    """Mock implementation of Praneesh's ProgressRepository for isolated testing."""

    def __init__(self, completed_by_learner: dict[int, list[int]] | None = None) -> None:
        self.completed_by_learner = completed_by_learner or {}

    def get_completed_course_ids(self, learner_id: int) -> list[int]:
        return list(self.completed_by_learner.get(learner_id, []))


class DuplicateCourseRepository(CourseRepository):
    """Repository stub that returns duplicate ORM course rows to test service dedup."""

    def get_courses_by_skill_ids(
        self,
        skill_ids: list[int],
        *,
        difficulty_level: str | None = None,
        exclude_course_ids: list[int] | None = None,
    ) -> list[Course]:
        rows = super().get_courses_by_skill_ids(
            skill_ids,
            difficulty_level=difficulty_level,
            exclude_course_ids=exclude_course_ids,
        )
        return rows + rows


def _seed_recommendation_data(
    db_session: Session, *, include_courses: bool = True
) -> dict[str, Any]:
    """Seed skills, role, learners, and optionally courses for recommendation tests."""
    python = Skill(skill_name="Python", category="Programming")
    sql = Skill(skill_name="SQL", category="Database")
    stats = Skill(skill_name="Statistics", category="Analytics")
    power_bi = Skill(skill_name="Power BI", category="Visualization")
    db_session.add_all([python, sql, stats, power_bi])
    db_session.flush()

    data_analyst = JobRole(
        role_name="Data Analyst",
        description="Analyzes datasets and builds dashboards.",
    )
    db_session.add(data_analyst)
    db_session.flush()

    db_session.add_all(
        [
            RoleSkill(role_id=data_analyst.role_id, skill_id=python.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=sql.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=stats.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=power_bi.skill_id),
        ]
    )

    learner = Learner(
        full_name="Ananya",
        email="ananya@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=data_analyst.role_id,
    )
    other_learner = Learner(
        full_name="Karthik",
        email="karthik@example.com",
        password_hash=hash_password("StrongPass123"),
        target_role_id=data_analyst.role_id,
    )
    db_session.add_all([learner, other_learner])
    db_session.flush()

    db_session.add_all(
        [
            LearnerSkill(learner_id=learner.learner_id, skill_id=python.skill_id),
            LearnerSkill(learner_id=learner.learner_id, skill_id=sql.skill_id),
        ]
    )

    courses_map: dict[str, Course] = {}
    if include_courses:
        c_stats_beginner = Course(
            title="Applied Statistics Fundamentals",
            description="Statistics fundamentals",
            difficulty_level="Beginner",
            estimated_hours=12.0,
        )
        c_power_bi_inter = Course(
            title="Power BI Dashboards",
            description="Build interactive BI reports and DAX measures.",
            difficulty_level="Intermediate",
            estimated_hours=15.5,
        )
        c_stats_and_bi_adv = Course(
            title="Analytics with Statistics and Power BI",
            description="End-to-end statistical modeling and Power BI dashboards.",
            difficulty_level="Advanced",
            estimated_hours=24.0,
        )
        c_python_and_stats = Course(
            title="Python for Statistical Analysis",
            description="Apply Python to core statistical techniques.",
            difficulty_level="Beginner",
            estimated_hours=10.0,
        )
        c_python_only = Course(
            title="Python Programming Basics",
            description="Core Python syntax and data structures.",
            difficulty_level="Beginner",
            estimated_hours=8.0,
        )
        c_sql_only = Course(
            title="SQL Query Mastery",
            description="Joins, CTEs, and aggregations in SQL.",
            difficulty_level="Intermediate",
            estimated_hours=9.0,
        )
        db_session.add_all(
            [
                c_stats_beginner,
                c_power_bi_inter,
                c_stats_and_bi_adv,
                c_python_and_stats,
                c_python_only,
                c_sql_only,
            ]
        )
        db_session.flush()

        db_session.add_all(
            [
                CourseSkill(course_id=c_stats_beginner.course_id, skill_id=stats.skill_id),
                CourseSkill(course_id=c_power_bi_inter.course_id, skill_id=power_bi.skill_id),
                CourseSkill(course_id=c_stats_and_bi_adv.course_id, skill_id=stats.skill_id),
                CourseSkill(course_id=c_stats_and_bi_adv.course_id, skill_id=power_bi.skill_id),
                CourseSkill(course_id=c_python_and_stats.course_id, skill_id=python.skill_id),
                CourseSkill(course_id=c_python_and_stats.course_id, skill_id=stats.skill_id),
                CourseSkill(course_id=c_python_only.course_id, skill_id=python.skill_id),
                CourseSkill(course_id=c_sql_only.course_id, skill_id=sql.skill_id),
            ]
        )
        courses_map = {
            "stats_beginner": c_stats_beginner,
            "power_bi_inter": c_power_bi_inter,
            "stats_and_bi_adv": c_stats_and_bi_adv,
            "python_and_stats": c_python_and_stats,
            "python_only": c_python_only,
            "sql_only": c_sql_only,
        }

    db_session.commit()

    return {
        "skills": {
            "Python": python,
            "SQL": sql,
            "Statistics": stats,
            "Power BI": power_bi,
        },
        "role": data_analyst,
        "learner": learner,
        "other_learner": other_learner,
        "courses": courses_map,
    }


def _build_missing_gap_payload(data: dict[str, Any]) -> dict[str, Any]:
    """Reference Data Analyst skill gap payload matching SYSTEM_ARCHITECTURE.md §5.4."""
    skills = data["skills"]
    role = data["role"]
    learner = data["learner"]
    return {
        "learner_id": learner.learner_id,
        "role_id": role.role_id,
        "role_name": role.role_name,
        "total_required_count": 4,
        "matched_count": 2,
        "missing_count": 2,
        "skill_coverage_pct": 50.00,
        "matched_skills": [
            {"skill_id": skills["Python"].skill_id, "skill_name": "Python"},
            {"skill_id": skills["SQL"].skill_id, "skill_name": "SQL"},
        ],
        "missing_skills": [
            {"skill_id": skills["Statistics"].skill_id, "skill_name": "Statistics"},
            {"skill_id": skills["Power BI"].skill_id, "skill_name": "Power BI"},
        ],
        "extra_skills": [],
    }


@contextmanager
def _create_test_client(
    db_session: Session,
    service: RecommendationService,
) -> Generator[TestClient, None, None]:
    """Mount recommendation_router on an isolated FastAPI app without editing main.py."""
    test_app = FastAPI()
    register_exception_handlers(test_app)
    test_app.include_router(recommendation_router, prefix=settings.API_V1_PREFIX)
    test_app.dependency_overrides[get_db] = lambda: db_session
    test_app.dependency_overrides[get_recommendation_service] = lambda: service

    with TestClient(test_app) as client:
        yield client


def _auth_headers(learner_id: int) -> dict[str, str]:
    token = create_access_token(learner_id)
    return {"Authorization": f"Bearer {token}"}


def test_recommendations_for_missing_statistics_and_power_bi(db_session: Session) -> None:
    """Missing skills course matching returns targeted courses and excludes known-only courses."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 200
    body = res.json()
    assert body["learner_id"] == learner_id
    assert body["role_name"] == "Data Analyst"
    assert body["missing_skill_count"] == 2

    titles = {course["title"] for course in body["recommended_courses"]}
    assert titles == {
        "Applied Statistics Fundamentals",
        "Power BI Dashboards",
        "Analytics with Statistics and Power BI",
        "Python for Statistical Analysis",
    }
    assert "Python Programming Basics" not in titles
    assert "SQL Query Mastery" not in titles


def test_excludes_already_completed_courses(db_session: Session) -> None:
    """Already-completed courses are excluded from recommendations (BR-11)."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id
    completed_id = data["courses"]["stats_beginner"].course_id

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: [completed_id]}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 200
    returned_ids = {c["course_id"] for c in res.json()["recommended_courses"]}
    assert completed_id not in returned_ids
    assert len(returned_ids) == 3


def test_deduplicates_multi_skill_course_and_lists_all_matched_skills(
    db_session: Session,
) -> None:
    """A course covering multiple missing skills appears once with all matched missing skills."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id
    multi_course = data["courses"]["stats_and_bi_adv"]

    service = RecommendationService(
        db_session,
        course_repository=DuplicateCourseRepository(db_session),
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    result = service.get_recommendations(learner_id)
    course_ids = [c.course_id for c in result.recommended_courses]
    assert len(course_ids) == len(set(course_ids))

    matched = next(
        c for c in result.recommended_courses if c.course_id == multi_course.course_id
    )
    assert {s.skill_name for s in matched.matched_missing_skills} == {
        "Statistics",
        "Power BI",
    }


def test_difficulty_filtering(db_session: Session) -> None:
    """Difficulty filter returns only courses matching the requested level."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            params={"difficulty_level": "Beginner"},
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 200
    courses = res.json()["recommended_courses"]
    assert {c["title"] for c in courses} == {
        "Applied Statistics Fundamentals",
        "Python for Statistical Analysis",
    }
    assert all(c["difficulty_level"] == "Beginner" for c in courses)


def test_skill_id_filtering_for_missing_and_known_skills(db_session: Session) -> None:
    """Skill filter narrows to one missing skill and returns empty for an already-known skill."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id
    power_bi_id = data["skills"]["Power BI"].skill_id
    python_id = data["skills"]["Python"].skill_id

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        missing_res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            params={"skill_id": power_bi_id},
            headers=_auth_headers(learner_id),
        )
        known_res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            params={"skill_id": python_id},
            headers=_auth_headers(learner_id),
        )

    assert missing_res.status_code == 200
    assert {c["title"] for c in missing_res.json()["recommended_courses"]} == {
        "Power BI Dashboards",
        "Analytics with Statistics and Power BI",
    }

    assert known_res.status_code == 200
    assert known_res.json()["missing_skill_count"] == 2
    assert known_res.json()["recommended_courses"] == []


def test_zero_missing_skills_returns_empty_list(db_session: Session) -> None:
    """When missing_skills is empty, return empty recommended_courses without querying courses."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id
    role = data["role"]

    gap_payload = {
        "learner_id": learner_id,
        "role_id": role.role_id,
        "role_name": role.role_name,
        "missing_skills": [],
    }
    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: gap_payload}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 200
    assert res.json()["missing_skill_count"] == 0
    assert res.json()["recommended_courses"] == []


def test_invalid_learner_id_and_authorization(db_session: Session) -> None:
    """Rejects unauthorized access (403) and non-existent learner_id (404)."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id
    other_id = data["other_learner"].learner_id
    missing_learner_id = 99999

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService({learner_id: _build_missing_gap_payload(data)}),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        forbidden_res = client.get(
            f"/api/v1/learners/{other_id}/recommendations",
            headers=_auth_headers(learner_id),
        )
        not_found_res = client.get(
            f"/api/v1/learners/{missing_learner_id}/recommendations",
            headers=_auth_headers(missing_learner_id),
        )

    assert forbidden_res.status_code == 403
    assert forbidden_res.json()["error"]["code"] == "FORBIDDEN"

    # Non-existent learner fails JWT lookup in get_current_learner -> 401 UNAUTHORIZED
    assert not_found_res.status_code == 401
    assert not_found_res.json()["error"]["code"] == "UNAUTHORIZED"

    # Service-level call for non-existent learner_id raises 404 NOT_FOUND
    try:
        service.get_recommendations(missing_learner_id)
        raise AssertionError("Expected NotFoundException for non-existent learner_id")
    except NotFoundException as exc:
        assert exc.status_code == 404
        assert exc.code == "NOT_FOUND"


def test_empty_course_catalog_returns_empty_recommendations(db_session: Session) -> None:
    """When missing skills exist but the course catalog is empty, returns an empty list."""
    data = _seed_recommendation_data(db_session, include_courses=False)
    learner_id = data["learner"].learner_id

    service = RecommendationService(
        db_session,
        skill_gap_service=SkillGapService(db_session),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 200
    body = res.json()
    assert body["missing_skill_count"] == 2
    assert body["recommended_courses"] == []


def test_integration_with_real_skill_gap_service(db_session: Session) -> None:
    """RecommendationService integrates cleanly with Selva's live SkillGapService."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id

    service = RecommendationService(
        db_session,
        skill_gap_service=SkillGapService(db_session),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    result = service.get_recommendations(learner_id, difficulty_level=DifficultyLevel.ADVANCED)
    assert result.role_name == "Data Analyst"
    assert result.missing_skill_count == 2
    assert [c.title for c in result.recommended_courses] == [
        "Analytics with Statistics and Power BI"
    ]


def test_target_role_not_set_error_propagates(db_session: Session) -> None:
    """400 TARGET_ROLE_NOT_SET from SkillGapService propagates through the router."""
    data = _seed_recommendation_data(db_session)
    learner_id = data["learner"].learner_id

    service = RecommendationService(
        db_session,
        skill_gap_service=FakeSkillGapService(
            BadRequestException(
                code="TARGET_ROLE_NOT_SET",
                message="Please select a target career role first.",
            )
        ),
        progress_repository=FakeProgressRepository({learner_id: []}),
    )

    with _create_test_client(db_session, service) as client:
        res = client.get(
            f"/api/v1/learners/{learner_id}/recommendations",
            headers=_auth_headers(learner_id),
        )

    assert res.status_code == 400
    assert res.json()["error"]["code"] == "TARGET_ROLE_NOT_SET"
