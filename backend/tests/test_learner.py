"""Unit and API tests for Module 1: Learner Profile Management (Owner: Sudharsan)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.repositories.learner_repository import LearnerRepository


def _register_learner(
    client: TestClient,
    *,
    full_name: str = "Ananya Sharma",
    email: str = "ananya@example.com",
    password: str = "secret123",
) -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert response.status_code == 201
    return response.json()


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_and_duplicate_email_conflict(client: TestClient) -> None:
    """Registering a learner succeeds (201) and duplicate email returns 409 CONFLICT."""
    created = _register_learner(client)
    assert created["email"] == "ananya@example.com"
    assert created["access_token"]

    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ananya Duplicate",
            "email": "ANANYA@example.com",
            "password": "secret123",
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "CONFLICT"


def test_login_and_invalid_credentials(client: TestClient) -> None:
    """Valid login returns token (200); wrong password returns 401 INVALID_CREDENTIALS."""
    _register_learner(client)

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "ananya@example.com", "password": "secret123"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "ananya@example.com", "password": "wrong-password"},
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_get_and_update_profile_and_validation(client: TestClient) -> None:
    """Profile retrieval/update persists fields; blank full_name fails with 422."""
    auth = _register_learner(client)
    learner_id = auth["learner_id"]
    headers = _auth_headers(auth["access_token"])

    profile = client.get(f"/api/v1/learners/{learner_id}", headers=headers)
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Ananya Sharma"
    assert profile.json()["current_skills"] == []
    assert profile.json()["completed_course_ids"] == []

    updated = client.put(
        f"/api/v1/learners/{learner_id}",
        headers=headers,
        json={
            "full_name": "Ananya S.",
            "education_level": "B.Tech CSE",
            "bio": "Preparing for Data Analyst placements.",
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["full_name"] == "Ananya S."
    assert body["email"] == "ananya@example.com"
    assert body["education_level"] == "B.Tech CSE"
    assert body["bio"] == "Preparing for Data Analyst placements."

    invalid = client.put(
        f"/api/v1/learners/{learner_id}",
        headers=headers,
        json={"full_name": "   ", "education_level": "B.Tech"},
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"


def test_add_remove_skill_and_duplicate_prevention(
    client: TestClient, seeded_catalog: dict
) -> None:
    """Adding/removing skills works; duplicate skill returns 409 (BR-03)."""
    auth = _register_learner(client)
    learner_id = auth["learner_id"]
    headers = _auth_headers(auth["access_token"])
    python_id = seeded_catalog["skills"]["Python"].skill_id

    added = client.post(
        f"/api/v1/learners/{learner_id}/skills",
        headers=headers,
        json={"skill_id": python_id},
    )
    assert added.status_code == 201
    assert added.json()["skill_name"] == "Python"
    assert added.json()["acquired_source"] == "Manual"

    duplicate = client.post(
        f"/api/v1/learners/{learner_id}/skills",
        headers=headers,
        json={"skill_id": python_id},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "DUPLICATE_ENTRY"

    deleted = client.delete(
        f"/api/v1/learners/{learner_id}/skills/{python_id}",
        headers=headers,
    )
    assert deleted.status_code == 204

    profile = client.get(f"/api/v1/learners/{learner_id}", headers=headers)
    assert profile.json()["current_skills"] == []

    missing_delete = client.delete(
        f"/api/v1/learners/{learner_id}/skills/{python_id}",
        headers=headers,
    )
    assert missing_delete.status_code == 404


def test_set_and_replace_target_role(
    client: TestClient, seeded_catalog: dict
) -> None:
    """Setting and replacing the active target role enforces BR-01."""
    auth = _register_learner(client)
    learner_id = auth["learner_id"]
    headers = _auth_headers(auth["access_token"])

    da_id = seeded_catalog["roles"]["Data Analyst"].role_id
    be_id = seeded_catalog["roles"]["Backend Developer"].role_id

    first = client.put(
        f"/api/v1/learners/{learner_id}/target-role",
        headers=headers,
        json={"role_id": da_id},
    )
    assert first.status_code == 200
    assert first.json()["target_role_name"] == "Data Analyst"

    replaced = client.put(
        f"/api/v1/learners/{learner_id}/target-role",
        headers=headers,
        json={"role_id": be_id},
    )
    assert replaced.status_code == 200
    assert replaced.json()["target_role_id"] == be_id
    assert replaced.json()["target_role_name"] == "Backend Developer"

    profile = client.get(f"/api/v1/learners/{learner_id}", headers=headers)
    assert profile.json()["target_role_id"] == be_id


def test_forbidden_access_to_another_learner(client: TestClient) -> None:
    """Accessing or modifying another learner's profile returns 403 FORBIDDEN."""
    learner_a = _register_learner(client, email="a@example.com")
    learner_b = _register_learner(client, full_name="Karthik", email="b@example.com")

    headers_a = _auth_headers(learner_a["access_token"])
    other_id = learner_b["learner_id"]

    res_get = client.get(f"/api/v1/learners/{other_id}", headers=headers_a)
    assert res_get.status_code == 403
    assert res_get.json()["error"]["code"] == "FORBIDDEN"

    res_put = client.put(
        f"/api/v1/learners/{other_id}",
        headers=headers_a,
        json={"full_name": "Hacked"},
    )
    assert res_put.status_code == 403

    unauth = client.get(f"/api/v1/learners/{other_id}")
    assert unauth.status_code == 401


def test_record_completed_course_syncs_skill_and_validates_score(
    client: TestClient, seeded_catalog: dict
) -> None:
    """Completed course requires score >= 60, syncs mapped skill, and rejects duplicates."""
    auth = _register_learner(client)
    learner_id = auth["learner_id"]
    headers = _auth_headers(auth["access_token"])
    course_id = seeded_catalog["courses"]["Applied Statistics Fundamentals"].course_id

    low_score = client.post(
        f"/api/v1/learners/{learner_id}/completed-courses",
        headers=headers,
        json={"course_id": course_id, "assessment_score": 55},
    )
    assert low_score.status_code == 400
    assert low_score.json()["error"]["code"] == "PASSING_SCORE_REQUIRED"

    ok = client.post(
        f"/api/v1/learners/{learner_id}/completed-courses",
        headers=headers,
        json={"course_id": course_id, "assessment_score": 82},
    )
    assert ok.status_code == 201
    assert ok.json()["status"] == "Completed"

    dup = client.post(
        f"/api/v1/learners/{learner_id}/completed-courses",
        headers=headers,
        json={"course_id": course_id, "assessment_score": 90},
    )
    assert dup.status_code == 409

    profile = client.get(f"/api/v1/learners/{learner_id}", headers=headers).json()
    assert profile["completed_course_ids"] == [course_id]
    assert [s["skill_name"] for s in profile["current_skills"]] == ["Statistics"]
    assert profile["current_skills"][0]["acquired_source"] == "CourseCompletion"


def test_repository_add_skill_is_idempotent_for_completion_sync(
    client: TestClient, db_session: Session, seeded_catalog: dict
) -> None:
    """LearnerRepository.add_skill(..., acquired_source='CourseCompletion') does not duplicate."""
    auth = _register_learner(client)
    learner_id = auth["learner_id"]
    python_id = seeded_catalog["skills"]["Python"].skill_id

    repo = LearnerRepository(db_session)
    first = repo.add_skill(learner_id, python_id, acquired_source="CourseCompletion")
    second = repo.add_skill(learner_id, python_id, acquired_source="CourseCompletion")

    assert first.learner_skill_id == second.learner_skill_id
