# Member 5 Integration Guide — Progress Tracking, Reports & Complete React Frontend

**Owner:** Praneesh (Full-Stack Developer)  
**Branch:** `member/praneesh`  
**Modules:** Module 4 (Progress Tracking), Module 5 (Reports), Complete React SPA (`frontend/`)

---

## 1. Backend Architecture & Reused Models

No existing ORM models, shared files, or teammate modules were overwritten or duplicated.

- **Reused ORM Models:** `backend/app/models/progress.py` (`CourseProgress`, `Assessment`), `backend/app/models/learner.py` (`Learner`, `LearnerSkill`), `backend/app/models/catalog.py` (`Course`, `CourseSkill`, `RoleSkill`, `Skill`, `JobRole`).
- **Reused Auth & Errors:** `get_current_learner`, `authorize_learner_access` (`app/core/dependencies.py`), and domain exceptions (`app/core/exceptions.py`).
- **Protocol Compatibility:** `ProgressRepository.get_completed_course_ids(learner_id) -> list[int]` implements the exact `CompletedCoursesProvider` protocol lazily imported by Sowmiya's `RecommendationService`.

### Created Backend Files

| Layer | File | Purpose |
| --- | --- | --- |
| Schemas | `backend/app/schemas/progress.py` | `CourseStatus`, `ProgressUpdateRequest`, `AssessmentUpdateRequest`, `CourseProgressItem`, `ProgressListResponse`, `AssessmentResponse` |
| Schemas | `backend/app/schemas/report.py` | `ReportLearnerInfo`, `ReportTargetRole`, `ReportSkillSummary`, `ReportLearningProgress`, `ReportResponse` |
| Repository | `backend/app/repositories/progress_repository.py` | All SQLAlchemy queries, transactional helpers, `get_completed_course_ids`, and duplicate-safe skill sync |
| Service | `backend/app/services/progress_service.py` | BR-05–BR-09 & BR-12 business rules, passing score enforcement, atomic completion + skill sync |
| Service | `backend/app/services/report_service.py` | Read-only aggregator reusing `LearnerService`, `SkillGapService`, `RecommendationService`, and `ProgressService` |
| Router | `backend/app/routers/progress_router.py` | REST endpoints for progress and assessments |
| Router | `backend/app/routers/report_router.py` | REST endpoint for consolidated report |
| Tests | `backend/tests/test_progress.py` | Unit & API tests for progress, assessments, rollback, auth, and BR-05 formula |
| Tests | `backend/tests/test_report.py` | Unit & API tests for report scenarios, read-only guarantee, and auth |

---

## 2. API Endpoints Implemented

All endpoints require `Authorization: Bearer <access_token>` and enforce `authorize_learner_access(learner_id, current_learner)`.

### Progress Tracking (`progress_router.py`)

| Method | Path | Request Body | Response |
| --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/progress` | — | `{ learner_id, overall_completion_pct, items: [...] }` |
| `PUT` | `/api/v1/learners/{learner_id}/progress/{course_id}` | `{ status, progress_pct? }` | `CourseProgressItem` |
| `PUT` | `/api/v1/learners/{learner_id}/progress/{course_id}/assessment` | `{ score }` | `AssessmentResponse` |

### Reports (`report_router.py`)

| Method | Path | Request Body | Response |
| --- | --- | --- | --- |
| `GET` | `/api/v1/learners/{learner_id}/report` | — | `ReportResponse` |

---

## 3. Pending Integration in Shared Files (For Technical Lead Approval)

Because `backend/app/main.py` is a shared file, it was **not modified**. To mount the completed routers on the main FastAPI app, add:

```python
from app.routers.recommendation_router import router as recommendation_router
from app.routers.progress_router import router as progress_router
from app.routers.report_router import router as report_router

app.include_router(recommendation_router, prefix=settings.API_V1_PREFIX)
app.include_router(progress_router, prefix=settings.API_V1_PREFIX)
app.include_router(report_router, prefix=settings.API_V1_PREFIX)
```

### Other Pending Dependencies from Team
1. **Catalog Endpoints (`Purusouth`)**: `GET /api/v1/roles`, `GET /api/v1/skills`, and `GET /api/v1/courses` are not yet implemented. The React `ProfilePage` handles their absence gracefully by letting the user input a numeric role/skill ID while displaying an informational banner.
2. **Seed Data (`Purusouth`)**: `app/seed/` is not yet present in the repo.
3. **PostgreSQL Live Environment**: Live DB testing requires a running PostgreSQL instance configured via `DATABASE_URL` in `.env`.

---

## 4. Complete React Frontend (`frontend/`)

Built with **React 18 + Vite + React Router 6 + Axios + Plain CSS** (responsive + print-friendly).

- **API Modules (`src/api/`)**: `client.js`, `authApi.js`, `catalogApi.js`, `learnerApi.js`, `skillGapApi.js`, `recommendationApi.js`, `progressApi.js`, `reportApi.js`
- **Context (`src/context/`)**: `AuthContext.jsx`
- **Components (`src/components/`)**: `Navbar`, `ProtectedRoute`, `StatusBadge`, `SkillTag`, `ProgressBar`, `LoadingSpinner`, `ErrorBanner`, `EmptyState`
- **Pages (`src/pages/`)**: `LoginPage`, `RegisterPage`, `DashboardPage`, `ProfilePage`, `SkillGapPage`, `RecommendationsPage`, `ProgressPage`, `ReportPage`
- **Styles (`src/styles/`)**: `global.css`, `print.css`

### Run Locally

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` requests to `http://localhost:8000` by default (override with `VITE_API_BASE_URL` if needed).
