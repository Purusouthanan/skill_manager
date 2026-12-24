# System Architecture Document

## Personalized Skill Gap Analysis and Learning Recommendation Platform

| Field | Value |
| --- | --- |
| **Document Version** | 1.0 (MVP) |
| **Status** | Draft for Team Sign-off |
| **Reference Document** | [PRD.md](PRD.md) |
| **Architecture Style** | Modular Monolith (Single Repository, Single Shared Database) |
| **Last Updated** | 2026-12-24 |
| **Technical Lead** | Purusouth |

---

## 1. High-Level Architecture

The platform is built as a **modular monolith** consisting of three runtime tiers: a single-page React frontend, a layered FastAPI REST backend, and a single shared PostgreSQL database. This architecture minimizes operational overhead for a five-member student team while preserving strict module boundaries and clear separation of concerns.

### 1.1 Technology Stack

| Layer | Technology | Responsibility |
| --- | --- | --- |
| **Frontend** | React + Vite | Responsive single-page application (SPA), routing, forms, report views, print-friendly CSS |
| **Backend** | Python + FastAPI | Modular REST API server, dependency injection, rule-based business logic, error handling |
| **ORM** | SQLAlchemy (2.x style) | Relational object mapping, query abstraction, transaction management |
| **Validation** | Pydantic (v2) | Request payload parsing, response serialization, strict input validation |
| **Database** | PostgreSQL | Single shared normalized relational database with persistent storage |
| **API Docs** | Swagger UI / OpenAPI | Auto-generated interactive REST documentation at `/docs` and `/redoc` |
| **Version Control** | Git + GitHub | Source control, feature branches, pull requests, and code reviews |
| **Containerization** | Docker + Docker Compose | Reproducible container images and local orchestration with persistent DB volume |
| **CI/CD** | GitHub Actions | Automated testing/validation on PRs and image publishing on merge to `main` |
| **Image Registry** | Docker Hub | Storage and distribution of versioned frontend and backend container images |

### 1.2 Component Communication

- **Frontend ↔ Backend:** The React SPA communicates exclusively with the FastAPI backend over HTTP/JSON using RESTful endpoints under `/api/v1`. Authenticated requests carry a bearer token in the `Authorization` header. CORS is configured on FastAPI to allow the frontend origin.
- **Backend ↔ Database:** FastAPI endpoints obtain a scoped SQLAlchemy database session via dependency injection. Only the **Repository** layer issues database queries through SQLAlchemy to PostgreSQL.
- **External Services:** None are required at runtime for the MVP (no AI/ML APIs, payment gateways, email providers, or third-party LMS scrapers).
- **CI/CD ↔ Docker Hub:** GitHub Actions is the sole automated actor interacting with Docker Hub to push validated container images after merges to `main`.

### 1.3 High-Level System Architecture Diagram

```mermaid
flowchart TB
    User["Learner / Academic Reviewer (Web Browser)"]

    subgraph Client["Presentation Tier"]
        FE["React + Vite SPA\n(Container: frontend)"]
    end

    subgraph Server["Application Tier (Modular Monolith)"]
        BE["FastAPI REST API\n(Container: backend)\nSwagger / OpenAPI (/docs)"]
    end

    subgraph Data["Data Tier"]
        DB[("PostgreSQL\nSingle Shared Database\n(Persistent Volume)")]
    end

    subgraph DevOps["Build & Registry (Non-Runtime)"]
        GH["GitHub Actions\n(CI Validation + Image Build)"]
        DH["Docker Hub\n(Image Registry)"]
    end

    User -- "HTTPS / Browser UI" --> FE
    FE -- "REST API (JSON + Bearer Token)\n/api/v1/*" --> BE
    BE -- "SQLAlchemy ORM\n(TCP / PostgreSQL Protocol)" --> DB
    GH -- "Build & Push on merge to main" --> DH
```

---

## 2. Backend Architecture

The FastAPI backend enforces a strict **5-layer architecture** inside a single deployable service. Every module uses the exact same layer separation so developers can read, review, and integrate each other's code effortlessly.

### 2.1 Layer Responsibilities

| Layer | Folder | Responsibility | Allowed Dependencies |
| --- | --- | --- | --- |
| **Routers** | `app/routers/` | Define HTTP routes, parse path/query/body via Pydantic, inject DB session & authenticated learner, return HTTP status codes and response schemas. **No SQL or business logic.** | `schemas/`, `services/`, `core/` |
| **Services** | `app/services/` | Implement all PRD business rules (`BR-01`–`BR-12`), coordinate repositories and allowed upstream services, raise domain exceptions. **No direct SQLAlchemy queries or HTTP objects.** | `repositories/`, allowed upstream `services/`, `schemas/`, `core/` |
| **Repositories** | `app/repositories/` | Encapsulate all SQLAlchemy queries, inserts, updates, deletes, and eager loading. **No business rules or HTTP logic.** | `models/`, SQLAlchemy `Session` |
| **Schemas** | `app/schemas/` | Define Pydantic request and response DTOs, field constraints, enums, and JSON serialization (`snake_case`). **Completely separate from SQLAlchemy models.** | Pydantic types, shared enums |
| **Models** | `app/models/` | Define SQLAlchemy ORM table definitions, column types, primary/foreign keys, unique constraints, and indexes. | SQLAlchemy declarative `Base` |

Supporting shared packages (owned by Purusouth):

- **`app/core/`:** Application configuration (environment variables), database engine/session factory, security helpers (password hashing, token generation/validation), centralized exception handlers, and FastAPI dependencies (`get_db`, `get_current_learner`).
- **`app/seed/`:** Idempotent seed data loader for canonical skills, job roles, role-skill mappings, courses, and course-skill mappings.

### 2.2 Backend Layered Architecture Diagram

```mermaid
flowchart TD
    HTTP["Incoming HTTP Request (JSON)"] --> R["Routers Layer\napp/routers/\nHTTP routing, status codes, DI"]
    R --> SC["Schemas Layer\napp/schemas/\nPydantic request validation & response serialization"]
    R --> SV["Services Layer\napp/services/\nBusiness logic & PRD rules (BR-01 to BR-12)"]
    SV --> RP["Repositories Layer\napp/repositories/\nSQLAlchemy queries & persistence"]
    RP --> MD["Models Layer\napp/models/\nDatabase entities & constraints"]
    MD --> PG[("PostgreSQL Database")]
    SV -. "Domain Exceptions" .-> EH["Core Error Handler\napp/core/exceptions.py"]
    EH -. "Standard JSON Error" .-> HTTP
```

### 2.3 Separation of Concerns Rules

1. **No database queries inside routers or services:** All ORM queries live strictly in `repositories/`.
2. **No SQLAlchemy models returned directly from routers:** Responses must always be serialized through Pydantic schemas in `schemas/`.
3. **No duplicated business logic:** Formulas such as Skill Coverage Percentage (`BR-04`) and Overall Completion Percentage (`BR-05`) are implemented once in their owning service and reused by `reports`.
4. **Dependency injection for DB sessions:** Every request receives a SQLAlchemy `Session` via `Depends(get_db)` and closes it cleanly after the request completes.

---

## 3. Module Boundaries

All five modules live inside the same backend and frontend repositories. To prevent tight coupling and merge conflicts, each module has a single owner, owned entities, and strictly acyclic dependencies.

### 3.1 Ownership & Entity Matrix

| Module | Owner | Owned Entities (Tables) | Primary Responsibility |
| --- | --- | --- | --- |
| **Shared Foundation & Catalog** | Purusouth | `Skill`, `JobRole`, `RoleSkill`, `Course`, `CourseSkill` *(+ auth, core, seed, Docker, CI/CD)* | Authentication/session, database setup, seed data, catalog read APIs, error handling, integration, DevOps |
| **Learner Profile Management** | Sudharsan | `Learner`, `LearnerSkill` | Learner info CRUD, canonical current skills CRUD, single active target role selection (`BR-01`), profile summary |
| **Skill Gap Analysis** | Selva | *(None — stateless computation)* | Compare learner skills vs. target role skills (`BR-02`), classify matched/missing/extra skills, compute coverage % (`BR-04`) |
| **Learning Recommendation** | Sowmiya | *(None — stateless rule-based filtering)* | Map missing skills to uncompleted courses (`BR-11`), deduplicate multi-skill courses, filter by difficulty/skill |
| **Progress Tracking** | Praneesh | `CourseProgress`, `Assessment` | Track course status (`BR-06`), progress % (`BR-07`), assessment score (`BR-08`), completion sync (`BR-09`), overall completion % (`BR-05`) |
| **Reports** | Praneesh | *(None — read-only aggregation)* | Assemble learner info, current/missing skills, coverage %, recommendations, progress, and scores into a print-friendly report |

> **Design Note:** `completed_course_ids[]` referenced in `PRD.md` is derived directly from `CourseProgress` rows where `status = 'Completed'`. No duplicate `CompletedCourse` table is created.

### 3.2 Acyclic Module Dependency Rules (No Circular Dependencies)

Module dependencies must form a strict Directed Acyclic Graph (DAG):

| Module | Allowed to Call / Read | Must NOT Call |
| --- | --- | --- |
| **Catalog & Core** | *(None — base layer)* | Any feature module |
| **Learner Profile** | Catalog repositories | Skill Gap, Recommendation, Progress, Reports |
| **Progress Tracking** | Learner Profile service/repo (for completion sync `BR-09`), Catalog repos | Skill Gap, Recommendation, Reports |
| **Skill Gap Analysis** | Learner Profile repo, Catalog repos | Recommendation, Progress, Reports |
| **Learning Recommendation** | Skill Gap service, Progress repo (read-only completed IDs), Catalog repos | Reports |
| **Reports** | Learner Profile service, Skill Gap service, Recommendation service, Progress service | *(Top-level aggregator)* |

Because every arrow flows downward in this hierarchy, **circular dependencies are structurally impossible**.

---

## 4. Database Design

The platform uses a **single shared PostgreSQL database** normalized to Third Normal Form (3NF) with **9 core entities** and no redundant tables.

### 4.1 Entity Specifications

#### 1. `learners` *(Owner: Sudharsan)*
Stores learner account, profile details, and single active target career role.
- **PK:** `learner_id` (`INTEGER` / `BIGSERIAL` identity)
- **FK:** `target_role_id` → `job_roles.role_id` (`NULL` allowed until selected, `ON DELETE SET NULL`)
- **Columns:** `full_name` (`VARCHAR(120)`, NOT NULL), `email` (`VARCHAR(255)`, NOT NULL, UNIQUE), `password_hash` (`VARCHAR(255)`, NOT NULL), `education_level` (`VARCHAR(120)`, NULL), `bio` (`TEXT`, NULL), `created_at` (`TIMESTAMPTZ`, NOT NULL), `updated_at` (`TIMESTAMPTZ`, NOT NULL)
- **Indexes:** Unique index on `email`; index on `target_role_id`.

#### 2. `skills` *(Owner: Purusouth)*
Canonical master list of skills.
- **PK:** `skill_id` (`INTEGER` identity)
- **Columns:** `skill_name` (`VARCHAR(100)`, NOT NULL, UNIQUE), `category` (`VARCHAR(80)`, NULL)
- **Indexes:** Unique index on `skill_name` (case-insensitive functional unique index on `LOWER(skill_name)` recommended to enforce `BR-02`).

#### 3. `learner_skills` *(Owner: Sudharsan)*
Join table linking learners to their current skills.
- **PK:** `learner_skill_id` (`INTEGER` identity)
- **FK:** `learner_id` → `learners.learner_id` (`ON DELETE CASCADE`)
- **FK:** `skill_id` → `skills.skill_id` (`ON DELETE RESTRICT`)
- **Columns:** `acquired_source` (`VARCHAR(30)`, NOT NULL, default `'Manual'`, CHECK in `('Manual', 'CourseCompletion')`), `created_at` (`TIMESTAMPTZ`, NOT NULL)
- **Unique Constraint:** `uq_learner_skill (learner_id, skill_id)` (enforces `BR-03`).
- **Indexes:** Index on `learner_id`; index on `skill_id`.

#### 4. `job_roles` *(Owner: Purusouth)*
Predefined target career roles.
- **PK:** `role_id` (`INTEGER` identity)
- **Columns:** `role_name` (`VARCHAR(120)`, NOT NULL, UNIQUE), `description` (`TEXT`, NOT NULL)
- **Indexes:** Unique index on `role_name`.

#### 5. `role_skills` *(Owner: Purusouth)*
Join table defining required skills for each job role.
- **PK:** `role_skill_id` (`INTEGER` identity)
- **FK:** `role_id` → `job_roles.role_id` (`ON DELETE CASCADE`)
- **FK:** `skill_id` → `skills.skill_id` (`ON DELETE RESTRICT`)
- **Unique Constraint:** `uq_role_skill (role_id, skill_id)`.
- **Indexes:** Index on `role_id`; index on `skill_id`.

#### 6. `courses` *(Owner: Purusouth)*
Predefined curated learning courses.
- **PK:** `course_id` (`INTEGER` identity)
- **Columns:** `title` (`VARCHAR(180)`, NOT NULL), `description` (`TEXT`, NOT NULL), `difficulty_level` (`VARCHAR(20)`, NOT NULL, CHECK in `('Beginner', 'Intermediate', 'Advanced')`), `estimated_hours` (`NUMERIC(5,1)`, NOT NULL, CHECK `> 0`)
- **Unique Constraint:** `uq_course_title (title)`.
- **Indexes:** Index on `difficulty_level`.

#### 7. `course_skills` *(Owner: Purusouth)*
Join table mapping each course to one or more skills it teaches.
- **PK:** `course_skill_id` (`INTEGER` identity)
- **FK:** `course_id` → `courses.course_id` (`ON DELETE CASCADE`)
- **FK:** `skill_id` → `skills.skill_id` (`ON DELETE RESTRICT`)
- **Unique Constraint:** `uq_course_skill (course_id, skill_id)`.
- **Indexes:** Index on `course_id`; index on `skill_id`.

#### 8. `course_progress` *(Owner: Praneesh)*
Tracks a learner's status and completion percentage for a course.
- **PK:** `progress_id` (`INTEGER` identity)
- **FK:** `learner_id` → `learners.learner_id` (`ON DELETE CASCADE`)
- **FK:** `course_id` → `courses.course_id` (`ON DELETE RESTRICT`)
- **Columns:** `status` (`VARCHAR(20)`, NOT NULL, default `'Not Started'`, CHECK in `('Not Started', 'In Progress', 'Completed')`), `progress_pct` (`INTEGER`, NOT NULL, default `0`, CHECK `0 <= progress_pct AND progress_pct <= 100`), `completed_at` (`TIMESTAMPTZ`, NULL), `updated_at` (`TIMESTAMPTZ`, NOT NULL)
- **Unique Constraint:** `uq_learner_course_progress (learner_id, course_id)` (enforces `BR-03` — one progress record per learner per course).
- **Indexes:** Index on `(learner_id, status)` for fast completed-course and progress lookups.

#### 9. `assessments` *(Owner: Praneesh)*
Stores the learner's recorded assessment score for a tracked course.
- **PK:** `assessment_id` (`INTEGER` identity)
- **FK:** `progress_id` → `course_progress.progress_id` (`ON DELETE CASCADE`)
- **Columns:** `score` (`INTEGER`, NOT NULL, CHECK `0 <= score AND score <= 100`), `recorded_at` (`TIMESTAMPTZ`, NOT NULL), `updated_at` (`TIMESTAMPTZ`, NOT NULL)
- **Unique Constraint:** `uq_assessment_progress (progress_id)` (one active assessment score per tracked course in MVP; enforces unambiguous `BR-08` passing evaluation).
- **Indexes:** Unique index on `progress_id`.

### 4.2 Relationships and Cardinality Summary

| Relationship | Cardinality | Description |
| --- | --- | --- |
| `JobRole` → `Learner` | `1 : 0..*` | One job role may be targeted by many learners; each learner has at most **1** active target role (`BR-01`). |
| `Learner` ↔ `Skill` (via `LearnerSkill`) | `M : N` | A learner possesses many skills; a skill may be held by many learners. |
| `JobRole` ↔ `Skill` (via `RoleSkill`) | `M : N` | A job role requires many skills; a skill may be required by many roles. |
| `Course` ↔ `Skill` (via `CourseSkill`) | `M : N` | A course teaches one or more skills; a skill may be covered by multiple courses. |
| `Learner` ↔ `Course` (via `CourseProgress`) | `M : N` | A learner tracks many courses; each learner-course pair has at most one progress row. |
| `CourseProgress` → `Assessment` | `1 : 0..1` | A tracked course has zero or one active assessment score in the MVP. |

### 4.3 Database ER Diagram

```mermaid
erDiagram
    JOB_ROLES ||--o{ LEARNERS : "is active target for"
    LEARNERS ||--o{ LEARNER_SKILLS : "has"
    SKILLS ||--o{ LEARNER_SKILLS : "assigned to"
    JOB_ROLES ||--o{ ROLE_SKILLS : "requires"
    SKILLS ||--o{ ROLE_SKILLS : "required by"
    COURSES ||--o{ COURSE_SKILLS : "teaches"
    SKILLS ||--o{ COURSE_SKILLS : "covered by"
    LEARNERS ||--o{ COURSE_PROGRESS : "tracks"
    COURSES ||--o{ COURSE_PROGRESS : "tracked in"
    COURSE_PROGRESS ||--o| ASSESSMENTS : "evaluated by"

    LEARNERS {
        int learner_id PK
        int target_role_id FK "nullable"
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar education_level "nullable"
        text bio "nullable"
        timestamptz created_at
        timestamptz updated_at
    }

    SKILLS {
        int skill_id PK
        varchar skill_name UK
        varchar category "nullable"
    }

    LEARNER_SKILLS {
        int learner_skill_id PK
        int learner_id FK
        int skill_id FK
        varchar acquired_source
        timestamptz created_at
    }

    JOB_ROLES {
        int role_id PK
        varchar role_name UK
        text description
    }

    ROLE_SKILLS {
        int role_skill_id PK
        int role_id FK
        int skill_id FK
    }

    COURSES {
        int course_id PK
        varchar title UK
        text description
        varchar difficulty_level
        numeric estimated_hours
    }

    COURSE_SKILLS {
        int course_skill_id PK
        int course_id FK
        int skill_id FK
    }

    COURSE_PROGRESS {
        int progress_id PK
        int learner_id FK
        int course_id FK
        varchar status
        int progress_pct
        timestamptz completed_at "nullable"
        timestamptz updated_at
    }

    ASSESSMENTS {
        int assessment_id PK
        int progress_id FK, UK
        int score
        timestamptz recorded_at
        timestamptz updated_at
    }
```

---

## 5. API Contracts

All endpoints are prefixed with `/api/v1`, use plural resource naming, exchange JSON with `snake_case` keys, and are documented automatically by FastAPI Swagger/OpenAPI at `/docs`.

### 5.1 Common Response & Error Conventions

- **Auth Header (protected routes):** `Authorization: Bearer <access_token>`
- **Identifiers:** Consistently named `learner_id`, `skill_id`, `role_id`, `course_id`, `progress_id`, and `assessment_id`.
- **Standard Error Shape:** All `4xx` and `5xx` errors return a uniform JSON object:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Assessment score must be between 0 and 100.",
    "details": []
  }
}
```

| HTTP Status | Meaning | Common Error Codes |
| --- | --- | --- |
| `200 OK` | Successful read or update | — |
| `201 Created` | Resource successfully created | — |
| `204 No Content` | Resource successfully deleted | — |
| `400 Bad Request` | Business rule violation | `PASSING_SCORE_REQUIRED`, `TARGET_ROLE_NOT_SET`, `INVALID_STATUS_TRANSITION` |
| `401 Unauthorized` | Missing or invalid token | `UNAUTHORIZED`, `INVALID_CREDENTIALS` |
| `403 Forbidden` | Accessing another learner's resource | `FORBIDDEN` |
| `404 Not Found` | Referenced entity does not exist | `NOT_FOUND` |
| `409 Conflict` | Duplicate email, skill, or course | `CONFLICT`, `DUPLICATE_ENTRY` |
| `422 Unprocessable Entity` | Pydantic input schema validation failure | `VALIDATION_ERROR` |
| `500 Internal Server Error` | Unhandled server error | `INTERNAL_ERROR` |

---

### 5.2 Authentication & Catalog APIs *(Owner: Purusouth)*

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Register a new learner account | `{ full_name, email, password }` | `{ learner_id, full_name, email, access_token, token_type }` | `201`, `409`, `422` |
| `POST` | `/api/v1/auth/login` | Authenticate an existing learner | `{ email, password }` | `{ learner_id, full_name, email, access_token, token_type }` | `200`, `401`, `422` |
| `GET` | `/api/v1/roles` | List all predefined job roles | — | `[{ role_id, role_name, description, required_skills[] }]` | `200` |
| `GET` | `/api/v1/skills` | List all canonical skills | — | `[{ skill_id, skill_name, category }]` | `200` |
| `GET` | `/api/v1/courses` | List all seeded courses (optional `?skill_id=&difficulty_level=`) | — | `[{ course_id, title, description, difficulty_level, estimated_hours, mapped_skills[] }]` | `200` |
| `GET` | `/api/v1/health` | Service & DB health check | — | `{ status: "ok", database: "connected" }` | `200` |

---

### 5.3 Learner Profile APIs *(Owner: Sudharsan)*

> All endpoints require authentication and enforce that the token owner matches `learner_id`.

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}` | Fetch complete learner profile summary | — | `{ learner_id, full_name, email, education_level, bio, target_role_id, target_role_name, current_skills[], completed_course_ids[] }` | `200`, `401`, `403`, `404` |
| `PUT` | `/api/v1/learners/{learner_id}` | Update basic profile info | `{ full_name, education_level, bio }` | Updated profile summary object | `200`, `401`, `403`, `404`, `422` |
| `PUT` | `/api/v1/learners/{learner_id}/target-role` | Set or replace the 1 active target role (`BR-01`) | `{ role_id }` | `{ learner_id, target_role_id, target_role_name }` | `200`, `401`, `403`, `404`, `422` |
| `POST` | `/api/v1/learners/{learner_id}/skills` | Add a canonical skill to learner profile | `{ skill_id }` | `{ learner_id, skill_id, skill_name, acquired_source }` | `201`, `401`, `403`, `404`, `409` |
| `DELETE` | `/api/v1/learners/{learner_id}/skills/{skill_id}` | Remove a skill from learner profile (`BR-10`) | — | Empty body | `204`, `401`, `403`, `404` |
| `POST` | `/api/v1/learners/{learner_id}/completed-courses` | Record a previously completed course (creates/sets `Completed` progress) | `{ course_id, assessment_score }` | `{ progress_id, learner_id, course_id, status, completed_at }` | `201`, `400`, `401`, `403`, `404`, `409` |

---

### 5.4 Skill Gap Analysis APIs *(Owner: Selva)*

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/skill-gap` | Compute fresh skill gap against active target role (`BR-02`, `BR-04`) | — | See example below | `200`, `400`, `401`, `403`, `404` |

**Example `200 OK` Response (`GET /api/v1/learners/1/skill-gap`):**

```json
{
  "learner_id": 1,
  "role_id": 1,
  "role_name": "Data Analyst",
  "total_required_count": 4,
  "matched_count": 2,
  "missing_count": 2,
  "skill_coverage_pct": 50.00,
  "matched_skills": [
    { "skill_id": 1, "skill_name": "Python" },
    { "skill_id": 2, "skill_name": "SQL" }
  ],
  "missing_skills": [
    { "skill_id": 3, "skill_name": "Statistics" },
    { "skill_id": 4, "skill_name": "Power BI" }
  ],
  "extra_skills": []
}
```

---

### 5.5 Learning Recommendation APIs *(Owner: Sowmiya)*

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/recommendations` | Get deduplicated courses mapped to missing skills (`BR-11`). Optional query params: `difficulty_level`, `skill_id` | — | See example below | `200`, `400`, `401`, `403`, `404` |

**Example `200 OK` Response:**

```json
{
  "learner_id": 1,
  "role_id": 1,
  "role_name": "Data Analyst",
  "missing_skill_count": 2,
  "recommended_courses": [
    {
      "course_id": 10,
      "title": "Applied Statistics Fundamentals",
      "description": "Core probability, descriptive statistics, and hypothesis testing.",
      "difficulty_level": "Beginner",
      "estimated_hours": 12.0,
      "matched_missing_skills": [
        { "skill_id": 3, "skill_name": "Statistics" }
      ]
    }
  ]
}
```

---

### 5.6 Progress Tracking APIs *(Owner: Praneesh)*

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/progress` | List tracked courses and overall completion percentage (`BR-05`) | — | `{ learner_id, overall_completion_pct, items: [...] }` | `200`, `401`, `403`, `404` |
| `PUT` | `/api/v1/learners/{learner_id}/progress/{course_id}` | Create or update course status and progress percentage (`BR-06`–`BR-09`) | `{ status, progress_pct }` | `{ progress_id, learner_id, course_id, title, status, progress_pct, assessment_score, completed_at, updated_at }` | `200`, `400`, `401`, `403`, `404`, `422` |
| `PUT` | `/api/v1/learners/{learner_id}/progress/{course_id}/assessment` | Record or update assessment score (0–100) (`BR-08`) | `{ score }` | `{ assessment_id, progress_id, course_id, score, recorded_at, updated_at }` | `200`, `400`, `401`, `403`, `404`, `422` |

> **Validation Guarantee:** If `PUT /progress/{course_id}` requests `status: "Completed"` while no assessment score `>= 60` exists, the service returns `400 Bad Request` with error code `PASSING_SCORE_REQUIRED`. When valid, it sets `progress_pct = 100`, sets `completed_at`, and syncs mapped skill(s) into `learner_skills` within the same database transaction.

---

### 5.7 Reports APIs *(Owner: Praneesh)*

| Method | Endpoint | Purpose | Request Body | Success Response | Status |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/report` | Consolidated read-only learner report combining Modules 1–4 | — | See structure below | `200`, `401`, `403`, `404` |

**Response Payload Structure:**

```json
{
  "generated_at": "2026-12-24T10:00:00Z",
  "learner": { "learner_id": 1, "full_name": "Ananya", "email": "ananya@example.com" },
  "target_role": { "role_id": 1, "role_name": "Data Analyst" },
  "skill_summary": {
    "skill_coverage_pct": 50.00,
    "current_skills": [],
    "matched_skills": [],
    "missing_skills": [],
    "extra_skills": []
  },
  "recommended_courses": [],
  "learning_progress": {
    "overall_completion_pct": 0.00,
    "tracked_courses": []
  }
}
```

---

## 6. Project Folder Structure

A single monorepo houses `frontend/`, `backend/`, and `.github/workflows/`. Every backend developer writes code strictly inside the shared layered folders using consistent module-prefixed filenames.

```text
skill_management/
├── PRD.md
├── SYSTEM_ARCHITECTURE.md
├── README.md
├── docker-compose.yml                  # Orchestrates frontend, backend, postgres (Purusouth)
├── .env.example                        # Template environment variables
├── .gitignore
├── .github/
│   └── workflows/
│       ├── ci.yml                      # Automated lint & tests on PR / push (Purusouth)
│       └── publish-docker.yml          # Build & push images to Docker Hub on main merge (Purusouth)
│
├── backend/
│   ├── Dockerfile                      # Production backend image (Purusouth)
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py                     # FastAPI app initialization, CORS, router registration
│   │   ├── core/                       # Shared infra (Purusouth)
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── security.py
│   │   │   ├── dependencies.py
│   │   │   └── exceptions.py
│   │   ├── seed/                       # Idempotent seed data (Purusouth)
│   │   │   ├── seed_data.py
│   │   │   └── data/                   # JSON seed files (roles, skills, courses)
│   │   ├── models/                     # SQLAlchemy ORM entities
│   │   │   ├── __init__.py
│   │   │   ├── catalog.py              # Skill, JobRole, RoleSkill, Course, CourseSkill (Purusouth)
│   │   │   ├── learner.py              # Learner, LearnerSkill (Sudharsan)
│   │   │   └── progress.py             # CourseProgress, Assessment (Praneesh)
│   │   ├── schemas/                    # Pydantic request/response schemas
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                 # (Purusouth)
│   │   │   ├── catalog.py              # (Purusouth)
│   │   │   ├── learner.py              # (Sudharsan)
│   │   │   ├── skill_gap.py            # (Selva)
│   │   │   ├── recommendation.py       # (Sowmiya)
│   │   │   ├── progress.py             # (Praneesh)
│   │   │   └── report.py               # (Praneesh)
│   │   ├── repositories/               # Database queries only
│   │   │   ├── __init__.py
│   │   │   ├── catalog_repository.py   # (Purusouth)
│   │   │   ├── learner_repository.py   # (Sudharsan)
│   │   │   └── progress_repository.py  # (Praneesh)
│   │   ├── services/                   # Business logic & PRD rules
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py         # (Purusouth)
│   │   │   ├── catalog_service.py      # (Purusouth)
│   │   │   ├── learner_service.py      # (Sudharsan)
│   │   │   ├── skill_gap_service.py    # (Selva)
│   │   │   ├── recommendation_service.py # (Sowmiya)
│   │   │   ├── progress_service.py     # (Praneesh)
│   │   │   └── report_service.py       # (Praneesh)
│   │   └── routers/                    # FastAPI HTTP endpoints
│   │       ├── __init__.py
│   │       ├── auth_router.py          # (Purusouth)
│   │       ├── catalog_router.py       # (Purusouth)
│   │       ├── learner_router.py       # (Sudharsan)
│   │       ├── skill_gap_router.py     # (Selva)
│   │       ├── recommendation_router.py # (Sowmiya)
│   │       ├── progress_router.py      # (Praneesh)
│   │       └── report_router.py        # (Praneesh)
│   └── tests/
│       ├── conftest.py
│       ├── test_learner.py
│       ├── test_skill_gap.py
│       ├── test_recommendation.py
│       ├── test_progress.py
│       └── test_report.py
│
└── frontend/
    ├── Dockerfile                      # Multi-stage build + static serving (Purusouth)
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx                     # App routes and layout shell
        ├── api/                        # Centralized API client functions
        │   ├── client.js               # Base HTTP wrapper + auth header + error parser (Purusouth)
        │   ├── authApi.js              # (Purusouth)
        │   ├── catalogApi.js           # (Purusouth)
        │   ├── learnerApi.js           # (Sudharsan)
        │   ├── skillGapApi.js          # (Selva)
        │   ├── recommendationApi.js    # (Sowmiya)
        │   ├── progressApi.js          # (Praneesh)
        │   └── reportApi.js            # (Praneesh)
        ├── components/                 # Shared UI components (Navbar, Badges, Loading, ErrorBanner)
        ├── context/                    # AuthContext (Purusouth)
        ├── pages/                      # Route-level pages matching modules
        │   ├── LoginPage.jsx           # (Purusouth)
        │   ├── RegisterPage.jsx        # (Purusouth)
        │   ├── ProfilePage.jsx         # (Sudharsan)
        │   ├── SkillGapPage.jsx        # (Selva)
        │   ├── RecommendationsPage.jsx # (Sowmiya)
        │   ├── ProgressPage.jsx        # (Praneesh)
        │   └── ReportPage.jsx          # (Praneesh)
        └── styles/                     # Global & print-friendly CSS
            ├── global.css
            └── print.css
```

---

## 7. Coding Conventions

Every contributor must follow these repository-wide standards:

| Area | Standard |
| --- | --- |
| **Python variables & functions** | `snake_case` (e.g., `calculate_coverage_pct`, `missing_skills`) |
| **Python classes** | `PascalCase` (e.g., `SkillGapService`, `CourseProgress`) |
| **React components & files** | `PascalCase` (e.g., `SkillGapPage.jsx`, `CourseCard.jsx`) |
| **JSON keys & API payloads** | `snake_case` (matches Pydantic schemas and DB columns) |
| **Database tables & columns** | `snake_case`, plural table names (e.g., `course_progress.progress_pct`) |
| **API paths** | Consistent plural resource naming under `/api/v1/` |
| **Core identifiers** | Always use `learner_id`, `skill_id`, `role_id`, `course_id`, `progress_id`, and `assessment_id` |
| **ORM vs. DTOs** | Keep SQLAlchemy models (`app/models/`) and Pydantic schemas (`app/schemas/`) strictly separate |
| **DB sessions** | Always inject via FastAPI `Depends(get_db)` — never instantiate sessions inside routers or services |
| **Business logic reuse** | Zero duplicated formulas; call owning services instead of re-implementing calculations |
| **Error handling** | Raise standardized domain exceptions from `app/core/exceptions.py`; never return raw stack traces |

---

## 8. GitHub Collaboration Architecture

### 8.1 Branching Model

- **`main`:** Always stable, tested, and deployable. Direct pushes to `main` are **blocked** via branch protection rules.
- **Feature branches:** Created from the latest `main` using the naming convention:
  - `feature/<owner>-<module-or-task>` (e.g., `feature/sudharsan-learner-profile`, `feature/selva-skill-gap-api`, `feature/sowmiya-recommendations-ui`, `feature/praneesh-progress-reports`)
  - `fix/<owner>-<short-description>` for bug fixes
  - `chore/purusouth-<infra-task>` for Docker, CI/CD, and configuration changes

### 8.2 Pull Request & Code Review Process

1. Developer completes their task on their feature branch and writes/updates unit tests for their module.
2. Developer opens a Pull Request (PR) targeting `main`, describing what changed, which PRD requirement IDs are covered, and how it was tested.
3. **Automated CI check (`ci.yml`) must pass** (linting, backend `pytest`, frontend production build).
4. **Code Review Responsibilities:**
   - **Purusouth (Technical Lead)** reviews all PRs touching `core/`, `models/`, `docker-compose.yml`, `Dockerfile`s, workflows, or cross-module contracts — and provides final merge approval.
   - Peer reviews verify layer separation, naming conventions, and absence of unintended edits to another developer's module.
5. **Merge Requirements:** At least 1 approving review + green CI checks + resolved review comments + up-to-date with `main`. Use **Squash and Merge** to keep `main` history clean.
6. **Integration Strategy:** Developers sync their branches with `main` regularly (rebase or merge from `main`). Cross-module contract changes must be agreed upon with Purusouth before modifying shared schemas.

---

## 9. Docker and CI/CD Architecture

**Sole Owner:** **Purusouth** owns all Dockerfiles, Docker Compose configuration, GitHub Actions workflows, and Docker Hub credentials. Feature developers focus strictly on application code and tests — **they do not need to build application Docker images locally.**

### 9.1 Containerization Strategy

- **`backend/Dockerfile`:** Lightweight Python base image installing pinned dependencies from `requirements.txt`, copying `app/`, running the FastAPI server with Uvicorn on port `8000`.
- **`frontend/Dockerfile`:** Multi-stage build using a Node image to run `vite build`, then serving the static production bundle on port `80` (via lightweight static web server such as Nginx).
- **`docker-compose.yml`:** Orchestrates three containers on a shared internal Docker network:
  1. `postgres` — Official PostgreSQL image with a **named persistent volume** (`postgres_data`) and healthcheck.
  2. `backend` — Pulls the published backend image from Docker Hub, depends on healthy `postgres`, loads configuration from `.env`, exposes port `8000`.
  3. `frontend` — Pulls the published frontend image from Docker Hub, depends on `backend`, exposes port `5173` or `8080` mapped to container port `80`.

### 9.2 GitHub Actions Workflows

Two separate workflows ensure clean separation between validation and publishing:

1. **CI Validation Workflow (`.github/workflows/ci.yml`)**
   - **Trigger:** Pull requests targeting `main` and pushes to feature branches.
   - **Steps:**
     - Spin up a PostgreSQL service container for backend integration tests.
     - Run Python linting/syntax checks and `pytest` across `backend/tests/`.
     - Install frontend dependencies and run `npm run build` (and lint) to verify zero build errors.
   - **Does NOT** push any Docker images.

2. **Docker Publishing Workflow (`.github/workflows/publish-docker.yml`)**
   - **Trigger:** Push to `main` (i.e., **automatically after an approved PR is merged into `main`**).
   - **Credentials:** Authenticates to Docker Hub using **GitHub Repository Secrets**:
     - `DOCKERHUB_USERNAME`
     - `DOCKERHUB_TOKEN`
   - **Steps:**
     - Log in to Docker Hub.
     - Build and push backend image (`<dockerhub_username>/skill-gap-backend:latest` and `:<short-sha>`).
     - Build and push frontend image (`<dockerhub_username>/skill-gap-frontend:latest` and `:<short-sha>`).

### 9.3 Explicit CI/CD Boundaries

- Automated image pulling onto servers or **automated cloud deployment is intentionally NOT implemented**.
- All image builds and pushes happen in GitHub Actions; developers do not manually build or push Docker images.
- Secrets are never committed to Git; all credentials live strictly in GitHub Actions Secrets and local `.env` files (ignored by `.gitignore`).

### 9.4 GitHub Actions CI/CD Workflow Diagram

```mermaid
flowchart LR
    DEV["Developer Pushes\nFeature Branch"] --> PR["Open Pull Request\nto main"]
    PR --> CI["GitHub Actions: ci.yml\n- Backend pytest + lint\n- Frontend build + lint"]
    CI -- "Fails" --> DEV
    CI -- "Passes" --> REV["Peer Review &\nPurusouth Approval"]
    REV --> MERGE["Squash & Merge\ninto main"]
    MERGE --> PUB["GitHub Actions: publish-docker.yml\n- Login via GitHub Secrets\n- Build Backend & Frontend Images"]
    PUB --> DH["Docker Hub Registry\n(latest + commit SHA tags)"]
```

---

## 10. Main Application Data Flow

This sequence illustrates the complete reference scenario from `PRD.md`: Ananya knows `Python` and `SQL`, targets `Data Analyst`, views missing skills (`Statistics`, `Power BI`), receives targeted courses, completes a `Statistics` course with score `82`, and views her updated report.

```mermaid
sequenceDiagram
    actor Learner as Ananya (Browser)
    participant FE as React + Vite SPA
    participant BE as FastAPI Backend
    participant DB as PostgreSQL

    Learner->>FE: Save profile (Python, SQL, target: Data Analyst)
    FE->>BE: PUT /learners/{id}/target-role & POST /skills
    BE->>DB: Update learners & insert learner_skills
    DB-->>BE: OK
    BE-->>FE: Profile updated (200/201)

    Learner->>FE: Open Skill Gap Analysis
    FE->>BE: GET /learners/{id}/skill-gap
    BE->>DB: Read learner_skills & role_skills (Data Analyst)
    DB-->>BE: Required [Python, SQL, Statistics, Power BI]
    BE-->>FE: Matched [Python, SQL], Missing [Statistics, Power BI], Coverage 50.00%

    Learner->>FE: Open Learning Recommendations
    FE->>BE: GET /learners/{id}/recommendations
    BE->>DB: Query uncompleted courses mapped to [Statistics, Power BI]
    DB-->>BE: Matching courses
    BE-->>FE: Deduplicated course list with difficulty & duration

    Learner->>FE: Record assessment score 82 & mark Statistics course Completed
    FE->>BE: PUT /progress/{course_id}/assessment (score=82)
    BE->>DB: Upsert assessments
    FE->>BE: PUT /progress/{course_id} (status=Completed)
    BE->>DB: Transaction: update course_progress (100%, completed_at) + insert Statistics into learner_skills
    DB-->>BE: Committed
    BE-->>FE: Updated progress (200)

    Learner->>FE: Open Consolidated Report
    FE->>BE: GET /learners/{id}/report
    BE->>DB: Aggregate profile, skill gap (75.00%), recommendations, progress
    DB-->>BE: Latest data
    BE-->>FE: Full read-only report JSON
```

---

## 11. Architecture Verification Checklist

Before implementation begins, this architecture has been verified against all constraints:

- **PRD Alignment:** Every functional requirement (`FR-SYS`, `FR-PRO`, `FR-GAP`, `FR-REC`, `FR-TRK`, `FR-RPT`) and business rule (`BR-01`–`BR-12`) maps cleanly to dedicated endpoints, services, and database constraints.
- **Modular Monolith:** Single FastAPI backend, single React SPA, single shared PostgreSQL database — zero microservices or unnecessary distributed infrastructure.
- **No Circular Dependencies:** Strict acyclic module dependency hierarchy enforced across all layers.
- **Normalized Schema:** 9 clean relational tables with primary keys, foreign keys, unique constraints, CHECK constraints, and indexes — no redundant `CompletedCourse` table.
- **Team-Friendly Integration:** Identical `models / schemas / repositories / services / routers` layout across the entire team with explicit file ownership so all five developers can integrate into one working application smoothly.
- **CI/CD & Docker Boundaries:** Automated testing on PRs and automated Docker Hub publishing on merge to `main` using repository secrets, with no automated deployment or local image-building burden on developers.
