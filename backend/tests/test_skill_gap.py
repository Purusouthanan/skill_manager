"""Acceptance tests for Selva's skill-gap endpoint and coverage formula."""

import pytest

from app.core.security import create_access_token
from app.models.catalog import JobRole
from app.models.learner import Learner, LearnerSkill
from app.services.skill_gap_service import calculate_coverage_pct


@pytest.fixture
def analyst(db_session, seeded_catalog):
    learner = Learner(
        full_name="Ananya", email="ananya@example.com", password_hash="unused",
        target_role=seeded_catalog["roles"]["Data Analyst"],
    )
    db_session.add(learner)
    db_session.commit()
    return learner


def profile_url(learner):
    return f"/api/v1/learners/{learner.learner_id}"


def auth(learner):
    return {"Authorization": f"Bearer {create_access_token(learner.learner_id)}"}


def read_gap(client, learner):
    result = client.get(profile_url(learner) + "/skill-gap", headers=auth(learner))
    assert result.status_code == 200, result.text
    return result.json()


def test_reference_scenario_and_fresh_updates(client, db_session, seeded_catalog, analyst):
    skills = seeded_catalog["skills"]
    for name in ["Python", "SQL"]:
        db_session.add(LearnerSkill(learner_id=analyst.learner_id, skill_id=skills[name].skill_id))
    db_session.commit()

    def items(*names):
        return [{"skill_id": skills[name].skill_id, "skill_name": name} for name in names]

    assert read_gap(client, analyst) == {
        "learner_id": analyst.learner_id,
        "role_id": seeded_catalog["roles"]["Data Analyst"].role_id,
        "role_name": "Data Analyst",
        "total_required_count": 4,
        "matched_count": 2,
        "missing_count": 2,
        "skill_coverage_pct": 50.0,
        "matched_skills": items("Python", "SQL"),
        "missing_skills": items("Statistics", "Power BI"),
        "extra_skills": [],
    }
    course = seeded_catalog["courses"]["Applied Statistics Fundamentals"]
    result = client.post(
        profile_url(analyst) + "/completed-courses", headers=auth(analyst),
        json={"course_id": course.course_id, "assessment_score": 82},
    )
    assert result.is_success, result.text
    updated = read_gap(client, analyst)
    assert updated["skill_coverage_pct"] == 75.0
    assert updated["missing_skills"] == items("Power BI")

    result = client.put(
        profile_url(analyst) + "/target-role", headers=auth(analyst),
        json={"role_id": seeded_catalog["roles"]["Backend Developer"].role_id},
    )
    assert result.is_success, result.text
    changed = read_gap(client, analyst)
    assert changed["role_name"] == "Backend Developer"
    assert changed["matched_skills"] == items("Python", "SQL")
    assert changed["missing_skills"] == []
    assert changed["extra_skills"] == items("Statistics")
    assert changed["skill_coverage_pct"] == 100.0


def test_no_current_skills(client, analyst):
    gap = read_gap(client, analyst)
    assert gap["matched_skills"] == gap["extra_skills"] == []
    assert gap["missing_count"] == len(gap["missing_skills"]) == 4
    assert gap["skill_coverage_pct"] == 0.0


def test_role_without_requirements(client, db_session, analyst, seeded_catalog):
    analyst.target_role = JobRole(role_name="New role", description="Awaiting requirements")
    python = seeded_catalog["skills"]["Python"]
    db_session.add(LearnerSkill(learner_id=analyst.learner_id, skill_id=python.skill_id))
    db_session.commit()
    gap = read_gap(client, analyst)
    assert gap["total_required_count"] == gap["matched_count"] == gap["missing_count"] == 0
    assert gap["extra_skills"] == [{"skill_id": python.skill_id, "skill_name": "Python"}]
    assert gap["skill_coverage_pct"] == 0.0


@pytest.mark.parametrize(("matched", "required", "expected"), [(2, 3, 66.67), (1, 32, 3.13)])
def test_half_up_coverage(matched, required, expected):
    assert calculate_coverage_pct(matched, required) == expected


def test_target_role_required(client, db_session, analyst):
    analyst.target_role = None
    db_session.commit()
    result = client.get(profile_url(analyst) + "/skill-gap", headers=auth(analyst))
    assert result.status_code == 400
    error = result.json()["error"]
    assert error["code"] == "TARGET_ROLE_NOT_SET"
    assert error["message"] and error["details"] == []


def test_access_limited_to_authenticated_owner(client, analyst):
    result = client.get(profile_url(analyst) + "/skill-gap")
    assert result.status_code == 401
    assert result.json()["error"]["code"] == "UNAUTHORIZED"
    result = client.get(f"/api/v1/learners/{analyst.learner_id + 1}/skill-gap", headers=auth(analyst))
    assert result.status_code == 403
    assert result.json()["error"]["code"] == "FORBIDDEN"
