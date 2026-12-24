# Learner Profile Management — What Was Built & Why

**Owner:** Sudharsan (`feature/learner-profile` / `member/Sudhar`)  
**Module:** Module 1 — Learner Profile Management  
**Requirements Covered:** `FR-PRO-01` to `FR-PRO-06`, `BR-01`, `BR-03`, `BR-08`, `BR-09`, `BR-10`

---

## 1. Architecture Used (5-Layer Modular Monolith)

Following `SYSTEM_ARCHITECTURE.md`, the backend is organized into 5 strict layers so HTTP, business rules, validation, and database queries never mix:

```text
HTTP Request
   │
   ▼
routers/learner_router.py       ← HTTP routes, status codes, Depends(get_db), auth check
   │
   ▼
schemas/learner.py              ← Pydantic v2 request validation & response serialization (snake_case)
   │
   ▼
services/learner_service.py     ← Business rules (BR-01, BR-03, BR-08, BR-09, BR-10)
   │
   ▼
repositories/learner_repository.py ← All SQLAlchemy queries & transactions (no business logic)
   │
   ▼
models/learner.py               ← SQLAlchemy ORM tables: learners, learner_skills
```

### Why this separation matters
- **No SQL in routers or services:** If a query changes, only `learner_repository.py` changes.
- **No raw ORM models returned from APIs:** `schemas/learner.py` controls the exact JSON contract (`snake_case`, `learner_id`, `skill_id`, `role_id`).
- **Acyclic dependencies:** Learner Profile only reads from `catalog` (`Skill`, `JobRole`, `Course`) and `progress` (`CourseProgress` for deriving `completed_course_ids[]`), and never imports Skill Gap, Recommendation, or Reports.

---

## 2. Files Created & Ownership

### A. Your Owned Module Files (PR Deliverables)

| File | Purpose |
| --- | --- |
| `backend/app/models/learner.py` | Defines `Learner` (`learners` table) and `LearnerSkill` (`learner_skills` table) with `uq_learner_skill` unique constraint and `acquired_source` CHECK constraint (`'Manual'`, `'CourseCompletion'`). |
| `backend/app/schemas/learner.py` | Pydantic DTOs for profile response, profile update, target role update, skill add, and completed course recording. |
| `backend/app/repositories/learner_repository.py` | All SQLAlchemy queries for learners, skills, target role updates, derived `completed_course_ids[]`, and the idempotent `add_skill(..., acquired_source='CourseCompletion')` method used by Praneesh's Progress module (`BR-09`). |
| `backend/app/services/learner_service.py` | Enforces all Learner Profile business rules: 404 checks, read-only email on update, single active target role (`BR-01`), duplicate skill 409 conflict (`BR-03`), passing score `>= 60` (`BR-08`), and completion skill sync (`BR-09`). |
| `backend/app/routers/learner_router.py` | Exposes the 6 `/api/v1/learners/{learner_id}*` endpoints, enforcing JWT authentication and `authorize_learner_access` (403 if accessing another learner's data). |
| `backend/tests/test_learner.py` | 8 unit/API tests verifying registration, login, profile CRUD, validation (`422`), duplicate skills (`409`), target role replacement (`BR-01`), `403` isolation, completed-course skill sync (`BR-09`), and idempotent repository sync. |

### B. Local Phase 1 Foundation Files (Scaffolding)

Because Purusouth's Phase 1 foundation (`core/`, `catalog.py`, `main.py`) had not yet been merged into this branch, minimal Phase 1 files matching `SYSTEM_ARCHITECTURE.md` were created so your module runs and passes `pytest` standalone:

- `backend/requirements.txt`, `backend/pytest.ini`
- `backend/app/core/` (`config.py`, `database.py`, `security.py`, `exceptions.py`, `dependencies.py`)
- `backend/app/models/__init__.py`, `backend/app/models/catalog.py`, `backend/app/models/progress.py`
- `backend/app/schemas/auth.py`, `backend/app/services/auth_service.py`, `backend/app/routers/auth_router.py`
- `backend/app/main.py`
- `backend/tests/conftest.py`

> **PR Tip:** No `Dockerfile`, `docker-compose.yml`, or `.github/workflows/*` files were touched (respecting Purusouth's DevOps boundary). When opening your PR to `main`, if Purusouth has already merged Phase 1, keep Purusouth's versions of `core/`, `catalog.py`, `progress.py`, and `main.py` and merge only your Module 1 files.

---

## 3. Implemented Endpoints (`/api/v1/learners`)

| Method | Endpoint | Purpose | Key Rules |
| --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}` | Get full profile summary | Includes `current_skills[]` and derived `completed_course_ids[]` (no duplicate table). |
| `PUT` | `/api/v1/learners/{learner_id}` | Update `full_name`, `education_level`, `bio` | `email` is read-only; blank `full_name` returns `422`. |
| `PUT` | `/api/v1/learners/{learner_id}/target-role` | Set or replace active target role | Enforces `BR-01` (1 active role). |
| `POST` | `/api/v1/learners/{learner_id}/skills` | Add canonical skill (`Manual`) | Prevents duplicates with `409 DUPLICATE_ENTRY` (`BR-03`). |
| `DELETE` | `/api/v1/learners/{learner_id}/skills/{skill_id}` | Remove skill from profile | Immediately removes skill (`BR-10`). |
| `POST` | `/api/v1/learners/{learner_id}/completed-courses` | Record previously completed course | Requires `assessment_score >= 60` (`BR-08`), sets `Completed`, and syncs mapped skills (`BR-09`). |

---

## 4. How to Run Tests & Start Locally

From the `backend/` directory:

```powershell
# Run your unit tests
pytest -v tests/test_learner.py

# Run the FastAPI server (Swagger UI at http://127.0.0.1:8000/docs)
uvicorn app.main:app --reload
```

---

## 5. Test Execution Report (`pytest -v tests/test_learner.py`)

Executed from `backend/` using an isolated in-memory SQLite database (`PRAGMA foreign_keys=ON`):

```text
============================= test session starts =============================
platform win32 -- Python 3.13.12, pytest-9.1.1, pluggy-1.6.0 -- C:\Users\sudha\AppData\Local\Programs\Python\Python313\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\sudha\Desktop\SD\Skill_Manager\backend
configfile: pytest.ini
plugins: anyio-4.13.0
collecting ... collected 8 items

tests/test_learner.py::test_register_and_duplicate_email_conflict PASSED [ 12%]
tests/test_learner.py::test_login_and_invalid_credentials PASSED         [ 25%]
tests/test_learner.py::test_get_and_update_profile_and_validation PASSED [ 37%]
tests/test_learner.py::test_add_remove_skill_and_duplicate_prevention PASSED [ 50%]
tests/test_learner.py::test_set_and_replace_target_role PASSED           [ 62%]
tests/test_learner.py::test_forbidden_access_to_another_learner PASSED   [ 75%]
tests/test_learner.py::test_record_completed_course_syncs_skill_and_validates_score PASSED [ 87%]
tests/test_learner.py::test_repository_add_skill_is_idempotent_for_completion_sync PASSED [100%]

======================== 8 passed, 1 warning in 4.86s =========================
```

