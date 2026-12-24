# Praneesh Module Notes — Progress Tracking, Reports & React Frontend

**Owner:** Praneesh  
**Branch:** `praneesh`  
**Scope Covered:** `FR-TRK-01` to `FR-TRK-07`, `FR-RPT-01` to `FR-RPT-07`, `BR-05` to `BR-09`, `BR-12`, and the complete React + Vite frontend connecting all `/api/v1/*` modules.

## 1. Backend Files Created (5-Layer Architecture)

| Layer | File | Responsibility |
| --- | --- | --- |
| Models | `backend/app/models/progress.py` | `CourseProgress` (`course_progress`) and `Assessment` (`assessments`) ORM models with CHECK, FK, UNIQUE constraints, and indexes. |
| Schemas | `backend/app/schemas/progress.py` | `CourseStatus` enum and request/response DTOs for Progress Tracking (`snake_case`). |
| Schemas | `backend/app/schemas/report.py` | Consolidated read-only report DTOs matching `SYSTEM_ARCHITECTURE.md` Section 5.7. |
| Repository | `backend/app/repositories/progress_repository.py` | Pure SQLAlchemy queries for `CourseProgress` and `Assessment`, including `get_completed_course_ids(learner_id)` for Module 3 (Sowmiya). |
| Service | `backend/app/services/progress_service.py` | Enforces `BR-05`, `BR-06`, `BR-07`, `BR-08`, `BR-09`, and `BR-12` (half-up rounding to 2dp) plus atomic rollback on completion sync failure. |
| Service | `backend/app/services/report_service.py` | Read-only top-level aggregator combining Modules 1–4 with zero duplicated formulas. |
| Router | `backend/app/routers/progress_router.py` | `GET /progress`, `PUT /progress/{course_id}`, `PUT /progress/{course_id}/assessment` with learner authorization (`403 FORBIDDEN`). |
| Router | `backend/app/routers/report_router.py` | `GET /report` with learner authorization (`403 FORBIDDEN`). |
| Tests | `backend/tests/test_progress.py` | Unit tests covering `BR-05`–`BR-09`, `BR-12`, schema bounds, status transitions, multi-skill sync, and rollback. |
| Tests | `backend/tests/test_report.py` | Unit tests covering 0% (no target role), partial coverage (Ananya reference scenario), and 100% coverage reports. |

## 2. Frontend Files Created (`frontend/`)

- **API Layer (`frontend/src/api/`):** `client.js`, `authApi.js`, `catalogApi.js`, `learnerApi.js`, `skillGapApi.js`, `recommendationApi.js`, `progressApi.js`, `reportApi.js`.
- **Auth Context:** `frontend/src/context/AuthContext.jsx`.
- **Shared Components:** `Navbar.jsx`, `ProtectedRoute.jsx`, `StatusBadge.jsx`, `SkillTag.jsx`, `ProgressBar.jsx`, `LoadingSpinner.jsx`, `ErrorBanner.jsx`, `EmptyState.jsx`.
- **Pages:** `LoginPage.jsx`, `RegisterPage.jsx`, `DashboardPage.jsx`, `ProfilePage.jsx`, `SkillGapPage.jsx`, `RecommendationsPage.jsx`, `ProgressPage.jsx`, `ReportPage.jsx`.
- **Styles:** `global.css` (responsive desktop 1280px+ & mobile 375px+, `NFR-07` text labels paired with colors) and `print.css` (clean print/PDF layout for `ReportPage.jsx`).

No mock data is used anywhere in the application; every page calls the live `/api/v1/*` backend endpoints.

## 3. Upstream Dependencies Required for Full Live Integration

Because this branch started with only `PRD.md`, `SYSTEM_ARCHITECTURE.md`, and `IMPLEMENTATION_PLAN.md`, the following files owned by teammates were **intentionally NOT created or modified**:

1. **Purusouth (Technical Lead & DevOps):**
   - `backend/app/core/database.py` (`Base`, `get_db`)
   - `backend/app/core/dependencies.py` (`get_current_learner`)
   - `backend/app/main.py` (register `progress_router.router` and `report_router.router`, configure CORS)
   - `backend/app/models/catalog.py` (`Skill`, `JobRole`, `RoleSkill`, `Course`, `CourseSkill`)
   - `backend/app/repositories/catalog_repository.py` (`get_course_by_id`, `list_courses_by_ids`)
   - `backend/app/seed/seed_data.py` & `backend/requirements.txt`
   - `Dockerfile`s, `docker-compose.yml`, `.github/workflows/*`
2. **Sudharsan (Module 1 — Learner Profile):**
   - `backend/app/models/learner.py` (`Learner`, `LearnerSkill`)
   - `backend/app/repositories/learner_repository.py` (`get_by_id`, `add_skill(learner_id, skill_id, acquired_source='CourseCompletion')`)
   - `backend/app/services/learner_service.py` (`get_profile(learner_id)`)
3. **Selva (Module 2 — Skill Gap Analysis):**
   - `backend/app/services/skill_gap_service.py` (`analyze(learner_id)`)
4. **Sowmiya (Module 3 — Learning Recommendation):**
   - `backend/app/services/recommendation_service.py` (`get_recommendations(learner_id)`)
   - Calls `ProgressRepository.get_completed_course_ids(learner_id)` to exclude completed courses (`BR-11`).

## 4. Environment Variables (Frontend)

- `VITE_API_BASE_URL` *(optional, defaults to same-origin `/api/v1` via Vite proxy)*
- `VITE_API_PROXY_TARGET` *(optional, defaults to `http://localhost:8000`)*

## 5. Local Verification Commands

```powershell
# Backend unit tests (standalone)
python -m pytest skill_manager/backend/tests/test_progress.py skill_manager/backend/tests/test_report.py -v

# Frontend production build
npm --prefix skill_manager/frontend install
npm --prefix skill_manager/frontend run build
```

## 6. Router Registration Snippet (for Purusouth's `backend/app/main.py`)

```python
from app.routers.progress_router import router as progress_router
from app.routers.report_router import router as report_router

app.include_router(progress_router)
app.include_router(report_router)
```
