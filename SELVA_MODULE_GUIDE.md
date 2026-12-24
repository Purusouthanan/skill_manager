# Skill Gap Analysis — What Was Built & Why

**Owner** Selva · **Module 2** · **Working branch** `member/Selvaa`

The module answers a learner's question, “Which skills do I still need for my target role?” It implements the backend for `FR-GAP-01` through `FR-GAP-07` and the comparison and rounding rules in `BR-02`, `BR-04`, and `BR-12`.

## 1. Architecture and ownership

| Layer | File | Contribution |
| --- | --- | --- |
| Router | [skill_gap_router.py](backend/app/routers/skill_gap_router.py) | Checks the bearer token and learner ownership using the shared dependencies, then calls the service. |
| Schema | [skill_gap.py](backend/app/schemas/skill_gap.py) | Defines the response fields and the canonical ID and name returned for each skill. |
| Service | [skill_gap_service.py](backend/app/services/skill_gap_service.py) | Groups skills by canonical ID and calculates coverage. Recommendations and reports can call `SkillGapService(db).get_skill_gap(learner_id)` with their request's session. |
| Repository | [skill_gap_repository.py](backend/app/repositories/skill_gap_repository.py) | Reads the selected role's required skills. The service reuses Sudharsan's learner repository for the active role and current skills. |
| Models | [catalog.py](backend/app/models/catalog.py) | Reuses the existing `JobRole` and `RoleSkill` definitions. The unique role–skill pair identifies each requirement once. |

The two additions in [main.py](backend/app/main.py) register the router under the shared API prefix and expose its response schema in Swagger.

## 2. Endpoint and calculation

`GET /api/v1/learners/{learner_id}/skill-gap` takes a bearer token and returns the learner ID, role ID and name, total required count, matched count, missing count, coverage percentage, and three skill lists. Each entry contains `skill_id` and `skill_name`. The lists are ordered by skill ID.

| List | Membership |
| --- | --- |
| `matched_skills` | Skills the learner has that the role requires |
| `missing_skills` | Skills the role requires that the learner still needs |
| `extra_skills` | Skills the learner has outside the role's requirements |

Coverage is `100 × matched_count / total_required_count`, rounded half-up to two decimal places. A role with zero requirements returns zero coverage. The API returns a JSON number, so clients can render a value such as `50.0` as `50.00%`.

An authenticated learner who has yet to select a role receives `400 TARGET_ROLE_NOT_SET`. Missing or invalid credentials return `401 UNAUTHORIZED`. A request for another learner's analysis returns `403 FORBIDDEN`.

## 3. Data Analyst walkthrough

| Action | Matched skills | Missing skills | Extra skills | Coverage |
| --- | --- | --- | --- | --- |
| Ananya selects Data Analyst with Python and SQL on her profile | Python, SQL | Statistics, Power BI | None | 50.00% |
| She completes Applied Statistics Fundamentals with a score of 82 | Python, SQL, Statistics | Power BI | None | 75.00% |
| She switches to Backend Developer, which requires Python and SQL in the test catalog | Python, SQL | None | Statistics | 100.00% |

The existing course-completion flow adds Statistics to the learner's profile. The next skill-gap request reads the updated skills and role. Sowmiya's recommendation module can use `missing_skills` directly, and Praneesh's report can reuse the same coverage value.

## 4. Running the tests and opening Swagger

From `backend/`, with the dependencies from `requirements.txt` installed, run the tests against the project's isolated SQLite fixtures in PowerShell.

```powershell
$env:DATABASE_URL = 'sqlite:///:memory:'
python -m pytest -v tests/test_skill_gap.py
python -m pytest -v
```

For an interactive run, open a separate shell in `backend/` and set `DATABASE_URL` to a populated project database. With SQLAlchemy 2.1 and the project's psycopg2 driver, use the `postgresql+psycopg2://` URL scheme. Run `python -m uvicorn app.main:app --reload`, open `http://127.0.0.1:8000/docs`, authorize with a learner token, and expand **Skill Gap Analysis**.

## 5. Test execution report

**Verified on 24 December 2026.** Both runs used Windows, Python 3.13.8, pytest 9.2.0, and an in-memory SQLite database with foreign keys enabled.

| Test run | Passed | Failed | Skipped | Duration |
| --- | ---: | ---: | ---: | ---: |
| Selva's skill-gap module | 7 | 0 | 0 | 0.20 s |
| Full backend suite, including Selva's 7 tests and the 8 learner tests | 15 | 0 | 0 | 2.85 s |

Each run exited successfully and reported one Starlette deprecation warning about the shared test client's use of HTTPX.

| Tests | Verified result |
| --- | --- |
| Reference scenario and fresh updates | Verified the complete response at 50%, the increase to 75% after course completion, and the switch to 100% with Statistics classified as extra. |
| Empty skill sets | A learner with zero skills sees all four requirements as missing. A role with zero requirements gives 0% coverage and lists the learner's skills as extra. |
| Decimal rounding | Two of three gives 66.67%. One of 32 gives 3.13%, exercising an exact half-up tie. |
| Role selection and access | Verified the error envelopes for an unset target role, missing credentials, and a different learner ID. |

[Selva's seven tests](backend/tests/test_skill_gap.py) ran alongside the eight existing learner tests. The generated OpenAPI document also exposed the endpoint with `SkillGapResponse` as its success schema.
