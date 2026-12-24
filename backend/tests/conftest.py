"""Shared pytest fixtures using an isolated in-memory SQLite database."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.catalog import Course, CourseSkill, JobRole, RoleSkill, Skill


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide a clean database session with foreign keys enabled for each test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine, future=True
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seeded_catalog(db_session: Session) -> dict[str, object]:
    """Seed canonical skills, job roles, and a course for Learner Profile tests."""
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
    backend_dev = JobRole(
        role_name="Backend Developer",
        description="Builds REST APIs and relational databases.",
    )
    db_session.add_all([data_analyst, backend_dev])
    db_session.flush()

    db_session.add_all(
        [
            RoleSkill(role_id=data_analyst.role_id, skill_id=python.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=sql.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=stats.skill_id),
            RoleSkill(role_id=data_analyst.role_id, skill_id=power_bi.skill_id),
            RoleSkill(role_id=backend_dev.role_id, skill_id=python.skill_id),
            RoleSkill(role_id=backend_dev.role_id, skill_id=sql.skill_id),
        ]
    )

    stats_course = Course(
        title="Applied Statistics Fundamentals",
        description="Probability, descriptive statistics, and hypothesis testing.",
        difficulty_level="Beginner",
        estimated_hours=12.0,
    )
    db_session.add(stats_course)
    db_session.flush()

    db_session.add(
        CourseSkill(course_id=stats_course.course_id, skill_id=stats.skill_id)
    )
    db_session.commit()

    return {
        "skills": {
            "Python": python,
            "SQL": sql,
            "Statistics": stats,
            "Power BI": power_bi,
        },
        "roles": {
            "Data Analyst": data_analyst,
            "Backend Developer": backend_dev,
        },
        "courses": {
            "Applied Statistics Fundamentals": stats_course,
        },
    }
