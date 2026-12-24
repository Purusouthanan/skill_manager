# Implementation Plan

## Personalized Skill Gap Analysis and Learning Recommendation Platform

| Field | Value |
| --- | --- |
| **Document Version** | 1.0 (MVP) |
| **Status** | Ready for Sprint Execution |
| **Reference Documents** | [PRD.md](PRD.md), [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) |
| **Team Size** | 5 Developers |
| **Architecture Style** | Modular Monolith (React + Vite, FastAPI, PostgreSQL) |
| **Last Updated** | 2026-12-24 |

This plan translates [PRD.md](PRD.md) and [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) into concrete, independent, pull-request-ready tasks so all five team members can clone the repository, understand their exact boundaries, and execute in parallel without blocking one another.

---

## 1. Team Allocation Summary

| Member | Role | Feature Branch | Primary Scope | Owned Database Tables |
| --- | --- | --- | --- | --- |
| **Purusouth** | Technical Lead & DevOps Engineer | `feature/docker-cicd` *(+ initial foundation setup)* | Architecture, repo & folder setup, shared DB/core config, seed loader, auth utilities, Docker, Docker Hub, GitHub Actions CI/CD, PR reviews, integration, final testing | `skills` *(+ shared schema coordination)* |
| **Sudharsan** | Backend Developer | `feature/learner-profile` | Learner Profile Management (registration, profile retrieval/update, current skills CRUD, target job role selection, unit tests) | `learners`, `learner_skills` |
| **Selva** | Backend Developer | `feature/skill-gap-analysis` | Skill Gap Analysis (job-role requirements, skill comparison, matched/missing/extra skills, coverage %, unit tests) | `job_roles`, `role_skills` *(coordinated with Purusouth)* |
| **Sowmiya** | Backend Developer | `feature/learning-recommendation` | Learning Recommendation (course catalog & skill mapping, rule-based course recommendation, completed-course exclusion, unit tests) | `courses`, `course_skills` *(coordinated with Purusouth)* |
| **Praneesh** | Full-Stack Developer | `feature/progress-tracking` | Progress Tracking & Reports backend + React dashboard & all frontend module pages integrated with backend APIs | `course_progress`, `assessments` *(coordinated with Purusouth)* |

> **DevOps Boundary Rule:** **Purusouth is solely responsible for Dockerfiles, Docker Compose, Docker Hub, and GitHub Actions workflows.** No other team member may modify `Dockerfile`, `docker-compose.yml`, or `.github/workflows/*`.

---

## 2. Shared Development Rules

Every team member must follow these rules without exception:

1. **Strict Architecture Compliance:** Follow [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) exactly (modular monolith, 5-layer backend: `routers -> services -> repositories -> models`, with separate `schemas/`).
2. **Same Folder Structure:** Place all files strictly inside the documented repository paths (`backend/app/models/`, `schemas/`, `repositories/`, `services/`, `routers/`, and `frontend/src/`).
3. **Same Database Schema & Entity Names:** Use the 9 canonical tables defined in [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md). Never duplicate models or create alternative versions of shared entities.
4. **Naming Conventions:**
   - Python variables, functions, database tables/columns, and JSON fields: `snake_case`.
   - Python classes and React components: `PascalCase`.
   - Standard IDs everywhere: `learner_id`, `skill_id`, `role_id`, `course_id`, `progress_id`, `assessment_id`.
5. **ORM & Validation Separation:** Use SQLAlchemy exclusively for database operations inside `repositories/`, and Pydantic exclusively for request/response validation inside `schemas/`. Never return raw SQLAlchemy objects from routers.
6. **Thin Routers, Focused Services:** Keep HTTP routing and status codes in `routers/`, business rules (`BR-01`–`BR-12`) in `services/`, and SQLAlchemy queries in `repositories/`.
7. **Shared DB Session & DI:** Obtain database sessions only through FastAPI dependency injection (`Depends(get_db)`).
8. **Cross-Module Etiquette:** Never modify another member's module without coordinating first with Purusouth.
9. **No Unnecessary Complexity:** Do not introduce extra packages, microservices, AI/ML models, or abstractions outside the approved stack.

---

## 3. Shared Integration Contracts

To prevent mismatched assumptions during integration, all modules must conform to these exact contracts (matching [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) Section 5):

### 3.1 Cross-Module Dependency Flow

```mermaid
flowchart LR
    CORE["Purusouth\nCore, DB, Auth Utils,\nSkills & Seed Data"] --> LP["Sudharsan\nLearner Profile\n(/learners)"]
    CORE --> SG["Selva\nSkill Gap Analysis\n(/skill-gap)"]
    LP -- "current_skills[],\ntarget_role_id" --> SG
    CORE --> LR["Sowmiya\nLearning Recommendation\n(/recommendations)"]
    SG -- "missing_skills[]" --> LR
    CORE --> PR["Praneesh\nProgress Tracking\n(/progress)"]
    LP -- "sync mapped skill\non completion" --> PR
    PR -- "completed_course_ids[]" --> LR
    LP --> RPT["Praneesh\nReports\n(/report)"]
    SG --> RPT
    LR --> RPT
    PR --> RPT
    LP --> FE["Praneesh\nReact Frontend"]
    SG --> FE
    LR --> FE
    PR --> FE
    RPT --> FE
```

### 3.2 Exact Inter-Module Data Contracts

| Provider → Consumer | Endpoint / Internal Call | Guaranteed Payload / Fields |
| --- | --- | --- |
| **Purusouth → All** | `GET /api/v1/skills`, `GET /api/v1/roles`, `GET /api/v1/courses`, `GET /api/v1/health` | `skill_id`, `skill_name`, `category`; `role_id`, `role_name`, `description`, `required_skills[]`; `course_id`, `title`, `description`, `difficulty_level`, `estimated_hours`, `mapped_skills[]` |
| **Sudharsan → Selva** | `GET /api/v1/learners/{learner_id}` (or `LearnerRepository`) | `{ learner_id, full_name, email, education_level, bio, target_role_id, target_role_name, current_skills[], completed_course_ids[] }` |
| **Selva → Sowmiya** | `GET /api/v1/learners/{learner_id}/skill-gap` (or `SkillGapService`) | `{ learner_id, role_id, role_name, total_required_count, matched_count, missing_count, skill_coverage_pct, matched_skills[], missing_skills[], extra_skills[] }` |
| **Praneesh → Sowmiya** | `ProgressRepository.get_completed_course_ids(learner_id)` | `list[int]` of `course_id` values where `status == 'Completed'` |
| **Sowmiya → Praneesh** | `GET /api/v1/learners/{learner_id}/recommendations` | `{ learner_id, role_id, role_name, missing_skill_count, recommended_courses[{ course_id, title, description, difficulty_level, estimated_hours, matched_missing_skills[] }] }` |
| **Praneesh → Sudharsan (Sync)** | `LearnerRepository.add_skill(learner_id, skill_id, acquired_source='CourseCompletion')` | Idempotently inserts mapped skill(s) on course completion (`BR-09`) without duplicates (`BR-03`) |
| **All Backend → Praneesh (Frontend)** | All `/api/v1/*` routes | `snake_case` JSON; `Authorization: Bearer <access_token>`; standard error shape `{ error: { code, message, details } }` |

### 3.3 Standard Error Contract (All Modules)

Every `4xx` / `5xx` response must follow:
- `error.code`: uppercase identifier (e.g., `VALIDATION_ERROR`, `PASSING_SCORE_REQUIRED`, `TARGET_ROLE_NOT_SET`, `NOT_FOUND`, `CONFLICT`, `UNAUTHORIZED`, `FORBIDDEN`)
- `error.message`: clear human-readable sentence
- `error.details`: array of field-level validation issues (or empty array `[]`)

---

## 4. Database Ownership and Integration Order

Purusouth establishes the single shared PostgreSQL database configuration, declarative SQLAlchemy `Base`, and migration setup. Each developer implements their assigned SQLAlchemy model(s) reusing `Base` and existing foreign-key target tables—**never duplicating a model**.

### 4.1 Model Ownership Table

| Table Name | SQLAlchemy Class | Model File | Owner | Foreign Keys |
| --- | --- | --- | --- | --- |
| `skills` | `Skill` | `backend/app/models/catalog.py` | Purusouth | None (base entity) |
| `job_roles` | `JobRole` | `backend/app/models/catalog.py` *(coordinated)* | Selva | None |
| `role_skills` | `RoleSkill` | `backend/app/models/catalog.py` *(coordinated)* | Selva | `job_roles.role_id`, `skills.skill_id` |
| `courses` | `Course` | `backend/app/models/catalog.py` *(coordinated)* | Sowmiya | None |
| `course_skills` | `CourseSkill` | `backend/app/models/catalog.py` *(coordinated)* | Sowmiya | `courses.course_id`, `skills.skill_id` |
| `learners` | `Learner` | `backend/app/models/learner.py` | Sudharsan | `job_roles.role_id` (nullable) |
| `learner_skills` | `LearnerSkill` | `backend/app/models/learner.py` | Sudharsan | `learners.learner_id`, `skills.skill_id` |
| `course_progress` | `CourseProgress` | `backend/app/models/progress.py` | Praneesh | `learners.learner_id`, `courses.course_id` |
| `assessments` | `Assessment` | `backend/app/models/progress.py` | Praneesh | `course_progress.progress_id` |

> **Coordinated Shared File Note:** `job_roles`/`role_skills` (Selva) and `courses`/`course_skills` (Sowmiya) reside in `backend/app/models/catalog.py` as defined in `SYSTEM_ARCHITECTURE.md`. Purusouth creates the initial file skeleton during Phase 1 so Selva and Sowmiya can add/refine their models via reviewed PRs without merge conflicts.

### 4.2 Safe Model & Migration Merge Order

To avoid broken foreign-key references or failed migrations, merge database models into `main` in this exact sequence:

1. **Step 1:** `skills` *(Purusouth — base table, no FKs)*
2. **Step 2:** `job_roles` and `role_skills` *(Selva — FKs to `skills`)*
3. **Step 3:** `courses` and `course_skills` *(Sowmiya — FKs to `skills`)*
4. **Step 4:** `learners` and `learner_skills` *(Sudharsan — FKs to `job_roles` and `skills`)*
5. **Step 5:** `course_progress` and `assessments` *(Praneesh — FKs to `learners`, `courses`, and `course_progress`)*
6. **Step 6:** Seed data loader (`backend/app/seed/seed_data.py` by Purusouth) populates canonical skills, job roles, role-skill mappings, courses, and course-skill mappings idempotently.

---

## 5. GitHub Collaboration Workflow

### 5.1 Official Branch List

| Branch Name | Owner / Purpose |
| --- | --- |
| `main` | Protected integration branch; always stable and tested |
| `feature/learner-profile` | Sudharsan — Learner Profile Management |
| `feature/skill-gap-analysis` | Selva — Skill Gap Analysis |
| `feature/learning-recommendation` | Sowmiya — Learning Recommendation |
| `feature/progress-tracking` | Praneesh — Progress Tracking, Reports & Frontend |
| `feature/docker-cicd` | Purusouth — Dockerfiles, Docker Compose & GitHub Actions |

### 5.2 Mandatory Developer Workflow

1. Pull the latest `main` branch before starting work (`git checkout main && git pull origin main`).
2. Create or switch to **only your assigned feature branch** above.
3. Implement strictly your assigned files and unit tests.
4. Run your module's tests and verify zero errors locally.
5. Commit with clear, meaningful messages (e.g., `feat(skill-gap): calculate skill coverage percentage`).
6. Push your feature branch to GitHub.
7. Open a Pull Request (PR) targeting `main`, referencing covered `PRD.md` requirement IDs (`FR-*`, `BR-*`).
8. Wait for automated CI checks to pass and for **review and approval from Purusouth**.

### 5.3 Branch Protection Rules

- **Direct pushes to `main` are strictly prohibited.**
- **Only Purusouth (Technical Lead)** may merge approved PRs into `main` (using Squash and Merge).
- Any PR failing CI checks or missing unit tests will not be merged.

---

## 6. Implementation Phases

```mermaid
flowchart LR
    P1["Phase 1\nProject Foundation\n(Purusouth)"] --> P2["Phase 2\nIndependent Module\nDevelopment (All 5)"]
    P2 --> P3["Phase 3\nModule & Frontend\nIntegration"]
    P3 --> P4["Phase 4\nTesting & QA\nVerification"]
    P4 --> P5["Phase 5\nDocker & CI/CD\n(Purusouth)"]
    P5 --> P6["Phase 6\nFinal Delivery\n& Demo"]
```

### Phase 1 – Project Foundation *(Lead: Purusouth)*
1. Initialize GitHub repository, `.gitignore`, `.env.example`, and branch protection rules on `main`.
2. Create the complete `backend/` and `frontend/` folder skeleton matching `SYSTEM_ARCHITECTURE.md`.
3. Configure PostgreSQL connection, SQLAlchemy `Base`, `get_db` dependency, environment config, password hashing/JWT helpers, and standard exception handlers in `backend/app/core/`.
4. Create `backend/app/models/__init__.py` and initial `catalog.py` (`Skill` table + coordinated placeholders) and `backend/app/main.py` with CORS and `/api/v1/health`.
5. Freeze API contracts and distribute this plan so Phase 2 starts in parallel.

### Phase 2 – Independent Module Development *(All Members in Parallel)*
1. **Sudharsan (`feature/learner-profile`):** Build `Learner` and `LearnerSkill` models, schemas, repository, service, router, and unit tests.
2. **Selva (`feature/skill-gap-analysis`):** Complete `JobRole` and `RoleSkill` models/schemas, skill gap repository, service, router, and unit tests (using mock learner data until Sudharsan's PR merges).
3. **Sowmiya (`feature/learning-recommendation`):** Complete `Course` and `CourseSkill` models/schemas, course repository, rule-based recommendation service, router, and unit tests (using mock missing-skill lists until Selva's PR merges).
4. **Praneesh (`feature/progress-tracking`):** Build `CourseProgress` and `Assessment` models, schemas, progress repository/service/router, report service/router, unit tests, and initial React + Vite foundation (layout shell, navbar, routing, shared components).

### Phase 3 – Module Integration *(Coordinated by Purusouth)*
1. Merge models and migrations into `main` following the safe order in Section 4.2.
2. Load idempotent seed data (`roles`, `skills`, `courses`, mappings) via `backend/app/seed/seed_data.py`.
3. Connect **Learner Profile → Skill Gap Analysis** (`current_skills[]`, `target_role_id`).
4. Connect **Skill Gap Analysis → Learning Recommendation** (`missing_skills[]`).
5. Connect **Progress Tracking → Learner Profile** (completion skill sync `BR-09`) and **Progress → Recommendation** (`completed_course_ids[]` exclusion `BR-11`).
6. Connect **Reports** service to all four upstream modules.
7. Connect Praneesh's React frontend pages to all live `/api/v1/*` endpoints.

### Phase 4 – Testing & Quality Assurance *(All Members, Verified by Purusouth)*
1. Run all backend unit tests (`pytest`) across all five modules.
2. Verify all REST endpoints via Swagger UI (`/docs`) including error payloads (`400`, `401`, `403`, `404`, `409`, `422`).
3. Verify PostgreSQL constraints (unique constraints, foreign keys, CHECK constraints, clean rollback on failure).
4. Execute full end-to-end test of the *Data Analyst* reference scenario (`Python`, `SQL` → Missing: `Statistics`, `Power BI` at `50.00%` → complete `Statistics` with score `82` → Coverage updates to `75.00%` → Report matches live values).
5. Fix all blocker/critical validation or UI integration defects.

### Phase 5 – DevOps & Containerization *(Sole Owner: Purusouth)*
1. Create `backend/Dockerfile` and multi-stage `frontend/Dockerfile`.
2. Create `docker-compose.yml` orchestrating `postgres` (with persistent volume), `backend`, and `frontend`.
3. Configure Docker Hub repositories and store `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` in GitHub Repository Secrets.
4. Create `.github/workflows/ci.yml` (lint, backend `pytest` with PostgreSQL service, frontend build).
5. Create `.github/workflows/publish-docker.yml` (automatic build and push to Docker Hub on merge to `main` — **no automated pulling or cloud deployment**).
6. Verify CI passes on a test PR and Docker Hub receives tagged images (`latest` + commit SHA) after merge to `main`.

### Phase 6 – Final Delivery *(All Members, Coordinated by Purusouth)*
1. Perform full clean-environment startup verification using `docker-compose.yml` and documented setup steps.
2. Finalize root `README.md` (installation, environment variables, execution, Swagger docs link, architecture summary).
3. Finalize module-level documentation and test case summaries.
4. Conduct live academic demonstration walkthrough covering the end-to-end workflow and each member's contribution.

---

## 7. Task-Level Breakdown by Team Member

### 7.1 Member 1: Purusouth – Technical Lead & DevOps Engineer
- **Branch:** `feature/docker-cicd` *(plus initial foundation commit/PR)*
- **Owned Entities:** `Skill` (`skills`) + shared schema/migration coordination
- **Files to Create / Maintain:**
  - Root: `.gitignore`, `.env.example`, `docker-compose.yml`, `README.md`
  - Workflows: `.github/workflows/ci.yml`, `.github/workflows/publish-docker.yml`
  - Docker: `backend/Dockerfile`, `frontend/Dockerfile`
  - Backend core: `backend/requirements.txt`, `backend/pytest.ini`, `backend/app/main.py`, `backend/app/core/config.py`, `database.py`, `security.py`, `dependencies.py`, `exceptions.py`
  - Backend seed & catalog base: `backend/app/seed/seed_data.py`, `backend/app/seed/data/*.json`, `backend/app/models/catalog.py` (skeleton + `Skill`), `backend/app/schemas/auth.py`, `backend/app/schemas/catalog.py`, `backend/app/repositories/catalog_repository.py`, `backend/app/services/auth_service.py`, `backend/app/services/catalog_service.py`, `backend/app/routers/auth_router.py`, `backend/app/routers/catalog_router.py`
  - Testing setup: `backend/tests/conftest.py`
- **Features to Implement:**
  1. Repository initialization, folder skeleton, and branch protection rules.
  2. Database session factory, `get_db`, JWT/password utilities, and standardized exception handler.
  3. Idempotent seed data loader (minimum 4 job roles, canonical skills, mapped courses covering every required skill).
  4. Health check and shared catalog read endpoints.
  5. Separate Dockerfiles and Docker Compose with persistent PostgreSQL volume.
  6. GitHub Actions CI (`ci.yml`) and Docker Hub publishing (`publish-docker.yml`) using GitHub Secrets.
- **API Endpoints:** `POST /api/v1/auth/register` *(coordinated with Sudharsan)*, `POST /api/v1/auth/login`, `GET /api/v1/roles`, `GET /api/v1/skills`, `GET /api/v1/courses`, `GET /api/v1/health`.
- **Dependencies:** None to start Phase 1. Phase 5 depends on integrated `main` branch.
- **Tests Required:** Health check test, seed idempotency test, auth token generation/validation tests, CI pipeline verification.
- **Deliverables:** Working foundation, seed data, Docker & CI/CD pipelines, reviewed & merged `main`, root `README.md`.
- **Definition of Done:** Fresh clone runs backend/frontend tests in CI, images auto-publish to Docker Hub on merge to `main`, and all 5 modules run cleanly together.
- **PR Checklist:**
  - [ ] No secrets committed to Git.
  - [ ] Dockerfiles build cleanly in GitHub Actions.
  - [ ] `docker-compose.yml` uses persistent volume for PostgreSQL.
  - [ ] No automated deployment or server pull steps added.

---

### 7.2 Member 2: Sudharsan – Learner Profile Management
- **Branch:** `feature/learner-profile`
- **Owned Entities:** `Learner` (`learners`), `LearnerSkill` (`learner_skills`)
- **Files to Create:**
  - `backend/app/models/learner.py`
  - `backend/app/schemas/learner.py`
  - `backend/app/repositories/learner_repository.py`
  - `backend/app/services/learner_service.py`
  - `backend/app/routers/learner_router.py`
  - `backend/tests/test_learner.py`
- **Features to Implement:**
  1. Learner registration support (saving hashed password using Purusouth's `security.py`) and full profile retrieval.
  2. Basic profile update (`full_name`, `education_level`, `bio`).
  3. Add and remove canonical current skills with duplicate prevention (`BR-03`).
  4. Select or replace the **single active target job role** (`BR-01`).
  5. Expose `add_skill(..., acquired_source='CourseCompletion')` in `LearnerRepository` for Praneesh's completion sync (`BR-09`).
  6. Derive `completed_course_ids[]` cleanly from `course_progress` (no duplicate completed-course table).
- **API Endpoints:**
  - `GET /api/v1/learners/{learner_id}`
  - `PUT /api/v1/learners/{learner_id}`
  - `PUT /api/v1/learners/{learner_id}/target-role`
  - `POST /api/v1/learners/{learner_id}/skills`
  - `DELETE /api/v1/learners/{learner_id}/skills/{skill_id}`
  - `POST /api/v1/learners/{learner_id}/completed-courses` *(coordinated with Praneesh's `ProgressService`)*
- **Dependencies:** Purusouth's Phase 1 (`core/`, `Skill`, `JobRole` FK reference).
- **Tasks Completed First:** Database connection setup, `Base`, `skills` and `job_roles` tables merged.
- **Unit Tests Required:**
  - Register learner & duplicate email conflict (`409`).
  - Update profile & missing required field validation (`422`).
  - Add/remove skill & duplicate skill prevention (`409`).
  - Set and replace active target role (`BR-01`).
  - Unauthorized access to another learner's profile (`403`).
- **Deliverables:** Complete Learner Profile backend module, Swagger-documented routes, passing `test_learner.py`, brief module usage note.
- **Definition of Done:** All `FR-PRO-01` to `FR-PRO-06` endpoints work with persistent PostgreSQL storage and pass unit tests.
- **PR Checklist:**
  - [ ] No duplicate `Skill` or `JobRole` models created.
  - [ ] No SQL queries inside `learner_router.py` or `learner_service.py`.
  - [ ] Pydantic schemas separate from SQLAlchemy models.
  - [ ] All IDs use `learner_id`, `skill_id`, `role_id`.
  - [ ] `pytest backend/tests/test_learner.py` passes.

---

### 7.3 Member 3: Selva – Skill Gap Analysis
- **Branch:** `feature/skill-gap-analysis`
- **Owned Entities:** `JobRole` (`job_roles`), `RoleSkill` (`role_skills`) *(coordinated inside `catalog.py` with Purusouth)*
- **Files to Create / Update:**
  - `backend/app/models/catalog.py` *(add/finalize `JobRole`, `RoleSkill` — coordinated with Purusouth)*
  - `backend/app/schemas/skill_gap.py`
  - `backend/app/repositories/skill_gap_repository.py` *(read-only queries for role requirements & learner skills)*
  - `backend/app/services/skill_gap_service.py`
  - `backend/app/routers/skill_gap_router.py`
  - `backend/tests/test_skill_gap.py`
- **Features to Implement:**
  1. Rule-based canonical comparison between learner's current skills and target role's required skills (`BR-02`).
  2. Categorize skills into `matched_skills[]`, `missing_skills[]`, and `extra_skills[]`.
  3. Compute `skill_coverage_pct` rounded to **2 decimal places** (`BR-04`, `BR-12`).
  4. Handle edge cases: no target role (`400 TARGET_ROLE_NOT_SET`), 0 current skills (`0.00%`), all required skills matched (`100.00%`), extra skills excluded from coverage calculation.
  5. Always compute fresh results (no stale cache).
- **API Endpoints:**
  - `GET /api/v1/learners/{learner_id}/skill-gap`
- **Dependencies:** Purusouth's Phase 1 (`core/`, `Skill`), Sudharsan's `Learner`/`LearnerSkill` (mocked during parallel Phase 2).
- **Tasks Completed First:** `skills` table and `core/` setup merged.
- **Unit Tests Required:**
  - Reference scenario: `[Python, SQL]` vs *Data Analyst* `[Python, SQL, Statistics, Power BI]` → `50.00%`.
  - Zero current skills → `0.00%`.
  - All required skills matched → `100.00%`, empty `missing_skills[]`.
  - Extra non-required skills do not push coverage above `100.00%`.
  - Rounding check (e.g., 2/3 → `66.67%`).
  - No target role selected → `400 TARGET_ROLE_NOT_SET`.
- **Deliverables:** Skill gap module, `JobRole`/`RoleSkill` definitions, Swagger docs, passing `test_skill_gap.py`.
- **Definition of Done:** All `FR-GAP-01` to `FR-GAP-07` requirements pass acceptance tests using real `Learner` and `Skill` tables.
- **PR Checklist:**
  - [ ] Reuses existing `Learner`, `LearnerSkill`, and `Skill` models (zero duplicates).
  - [ ] Uses canonical ID/case-insensitive matching only (no AI/ML/fuzzy matching).
  - [ ] Exact JSON keys match Section 3.2 contract.
  - [ ] `pytest backend/tests/test_skill_gap.py` passes.

---

### 7.4 Member 4: Sowmiya – Learning Recommendation
- **Branch:** `feature/learning-recommendation`
- **Owned Entities:** `Course` (`courses`), `CourseSkill` (`course_skills`) *(coordinated inside `catalog.py` with Purusouth)*
- **Files to Create / Update:**
  - `backend/app/models/catalog.py` *(add/finalize `Course`, `CourseSkill` — coordinated with Purusouth)*
  - `backend/app/schemas/recommendation.py`
  - `backend/app/repositories/course_repository.py`
  - `backend/app/services/recommendation_service.py`
  - `backend/app/routers/recommendation_router.py`
  - `backend/tests/test_recommendation.py`
- **Features to Implement:**
  1. Maintain course-to-skill mappings (`courses` & `course_skills`).
  2. Call `SkillGapService` to retrieve the learner's `missing_skills[]`.
  3. Retrieve courses mapped to missing skills using **rule-based lookup only** (no ML/AI APIs).
  4. Exclude courses already in `completed_course_ids[]` (`BR-11`) and courses mapped only to already-known skills.
  5. Deduplicate courses that cover multiple missing skills, displaying all matched missing skills.
  6. Support optional filtering by `difficulty_level` (`Beginner`, `Intermediate`, `Advanced`) and `skill_id`.
  7. Return clean empty list when `missing_skills[]` is empty.
- **API Endpoints:**
  - `GET /api/v1/learners/{learner_id}/recommendations` *(supports `?difficulty_level=&skill_id=`)*
- **Dependencies:** Purusouth's Phase 1 (`core/`, `Skill`), Selva's `SkillGapService` (mocked in Phase 2), Praneesh's `ProgressRepository.get_completed_course_ids()` (mocked in Phase 2).
- **Tasks Completed First:** `skills` table and `core/` setup merged.
- **Unit Tests Required:**
  - Missing `[Statistics, Power BI]` returns only courses mapped to those skills.
  - Courses mapped solely to `[Python]` or `[SQL]` are excluded.
  - Already-completed courses are excluded (`BR-11`).
  - Multi-skill course appears once (deduplicated) with both skills listed.
  - Difficulty filter (`Beginner`) returns only matching courses.
  - Zero missing skills returns empty `recommended_courses[]`.
- **Deliverables:** Recommendation module, `Course`/`CourseSkill` definitions, Swagger docs, passing `test_recommendation.py`.
- **Definition of Done:** All `FR-REC-01` to `FR-REC-07` requirements pass acceptance tests cleanly with zero ML dependencies.
- **PR Checklist:**
  - [ ] No machine learning libraries or external AI APIs added.
  - [ ] Reuses existing `Skill` model and `SkillGapService`.
  - [ ] Deduplicates courses covering multiple missing skills.
  - [ ] `pytest backend/tests/test_recommendation.py` passes.

---

### 7.5 Member 5: Praneesh – Progress Tracking, Reports & Frontend
- **Branch:** `feature/progress-tracking`
- **Owned Entities:** `CourseProgress` (`course_progress`), `Assessment` (`assessments`)
- **Backend Files to Create:**
  - `backend/app/models/progress.py`
  - `backend/app/schemas/progress.py`
  - `backend/app/schemas/report.py`
  - `backend/app/repositories/progress_repository.py`
  - `backend/app/services/progress_service.py`
  - `backend/app/services/report_service.py`
  - `backend/app/routers/progress_router.py`
  - `backend/app/routers/report_router.py`
  - `backend/tests/test_progress.py`
  - `backend/tests/test_report.py`
- **Frontend Files to Create:**
  - `frontend/src/api/client.js`, `authApi.js`, `catalogApi.js`, `learnerApi.js`, `skillGapApi.js`, `recommendationApi.js`, `progressApi.js`, `reportApi.js`
  - `frontend/src/context/AuthContext.jsx`
  - `frontend/src/components/` *(Navbar, StatusBadge, SkillTag, LoadingSpinner, ErrorBanner)*
  - `frontend/src/pages/LoginPage.jsx`, `RegisterPage.jsx`, `ProfilePage.jsx`, `SkillGapPage.jsx`, `RecommendationsPage.jsx`, `ProgressPage.jsx`, `ReportPage.jsx`
  - `frontend/src/styles/global.css`, `frontend/src/styles/print.css`
- **Features to Implement:**
  1. **Progress Tracking Backend:** Track status (`Not Started`, `In Progress`, `Completed` — `BR-06`), individual progress % (`0`, `1–99` default `50`, `100` — `BR-07`), assessment score (`0–100`, `>= 60` required for completion — `BR-08`), `completed_at` timestamp, overall completion % (`BR-05`), and transactional skill sync to `learner_skills` (`BR-09`).
  2. **Reports Backend:** Read-only aggregation combining Modules 1–4 into one consistent JSON payload.
  3. **React Frontend:** Responsive dashboard & navigation across all five modules, login/register screens, profile management form, skill gap view, filterable recommendation cards, progress/score update controls, and print-friendly report page.
  4. **Frontend-API Integration:** Connect every page to the live FastAPI endpoints with loading states and inline error handling.
- **API Endpoints:**
  - `GET /api/v1/learners/{learner_id}/progress`
  - `PUT /api/v1/learners/{learner_id}/progress/{course_id}`
  - `PUT /api/v1/learners/{learner_id}/progress/{course_id}/assessment`
  - `GET /api/v1/learners/{learner_id}/report`
- **Dependencies:** Purusouth's Phase 1, Sudharsan's `Learner`/`LearnerRepository` (for FK & completion sync), Sowmiya's `Course`/`CourseSkill` & recommendation API, Selva's skill-gap API.
- **Tasks Completed First:** Database foundation + Phase 2 backend merges for live frontend integration.
- **Unit & Integration Tests Required:**
  - Reject assessment score `< 0` or `> 100` (`422`).
  - Reject marking `Completed` without score `>= 60` (`400 PASSING_SCORE_REQUIRED`).
  - Marking `Completed` with score `82` sets `progress_pct = 100`, records `completed_at`, and adds mapped skill to `learner_skills`.
  - Overall completion % rounds to 2 decimal places (`BR-05`, `BR-12`).
  - Report matches live output from Modules 1–4 for 0%, partial, and 100% learners.
  - Frontend production build (`npm run build`) completes with zero errors.
- **Deliverables:** Progress & Reports backend modules, complete integrated React frontend, passing `test_progress.py` and `test_report.py`, print-friendly report styling.
- **Definition of Done:** All `FR-TRK-01` to `FR-TRK-07` and `FR-RPT-01` to `FR-RPT-07` work end-to-end in the browser with live backend persistence.
- **PR Checklist:**
  - [ ] No business logic duplicated in frontend or `report_service.py`.
  - [ ] Color indicators paired with text labels (`NFR-07`).
  - [ ] Print styles work cleanly on `ReportPage.jsx`.
  - [ ] `pytest` for progress/report and `npm run build` both pass.
  - [ ] No changes made to Dockerfiles or `.github/workflows/*`.

---

## 8. Integration Safety Checklist

Purusouth verifies this checklist before approving final integration into `main`:

- [ ] All five modules connect to the **single shared PostgreSQL database**.
- [ ] Zero duplicate models exist (`Learner`, `Skill`, `JobRole`, `Course`, `CourseProgress`, `Assessment` each exist exactly once).
- [ ] All API request/response keys are `snake_case` and match `SYSTEM_ARCHITECTURE.md`.
- [ ] All Python imports resolve cleanly with zero missing modules or typos.
- [ ] **No circular dependencies** exist (verified against the acyclic DAG in `SYSTEM_ARCHITECTURE.md` Section 3.2).
- [ ] All environment variables match `.env.example` consistently across backend and frontend.
- [ ] Database schema creation and idempotent seed script run cleanly on an empty database.
- [ ] FastAPI server starts cleanly and Swagger UI (`/docs`) renders all endpoints.
- [ ] React frontend builds cleanly and communicates with backend APIs without CORS errors.
- [ ] GitHub Actions `ci.yml` passes all backend tests and frontend build checks.
- [ ] Docker images build and publish to Docker Hub via `publish-docker.yml` on merge to `main`.

---

## 9. Deliverable and Documentation Standards

### 9.1 Per-Member Deliverables

Each developer must submit via their assigned feature branch PR:
1. Clean, convention-compliant **source code** within their assigned paths.
2. Passing **unit tests** verifying normal flows, business rules, and edge cases.
3. **API documentation** (automatic FastAPI docstrings + request/response schemas visible in `/docs`).
4. List of any **environment variables** used (coordinated with Purusouth in `.env.example`).
5. A brief **module note** in the PR description (or short markdown section) explaining how to test their module.

### 9.2 Root Project `README.md` *(Owner: Purusouth)*

The final repository must include a root `README.md` covering:
- Project overview and team roles.
- Prerequisites and local installation instructions.
- Environment variable configuration (`.env.example` reference).
- How to run the database, seed data, backend, and frontend locally (and via Docker Compose).
- Link to Swagger/OpenAPI documentation (`/docs`).
- Reference links to [PRD.md](PRD.md), [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md), and [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

---

## 10. Cross-Check Summary

This implementation plan has been cross-checked against [PRD.md](PRD.md) and [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md):

- **PRD Coverage:** All P0 and P1 requirements (`FR-SYS`, `FR-PRO`, `FR-GAP`, `FR-REC`, `FR-TRK`, `FR-RPT`) and business rules (`BR-01`–`BR-12`) are mapped to specific owners and tasks. Zero new features outside the PRD were added.
- **Architecture Consistency:** Exact 5-layer backend structure, 9 normalized tables, `/api/v1` REST contracts, `snake_case` JSON/DB conventions, and acyclic dependencies match `SYSTEM_ARCHITECTURE.md`.
- **Branch Naming:** Uses the exact assigned branches (`main`, `feature/learner-profile`, `feature/skill-gap-analysis`, `feature/learning-recommendation`, `feature/progress-tracking`, `feature/docker-cicd`), superseding generic example names for sprint execution.
- **DevOps Exclusivity:** Dockerfiles, Docker Compose, Docker Hub, and GitHub Actions are assigned exclusively to **Purusouth**.
- **No Code / No Mutations:** Zero application source code was generated; `PRD.md` and `SYSTEM_ARCHITECTURE.md` remain unmodified.
