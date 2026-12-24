# Product Requirements Document (PRD)

## Personalized Skill Gap Analysis and Learning Recommendation Platform

| Field | Value |
| --- | --- |
| **Document Version** | 1.0 (MVP) |
| **Status** | Draft for Team Sign-off |
| **Project Type** | Team-Based Academic Software Project |
| **Last Updated** | 2026-12-24 |
| **Team Size** | 5 Developers |
| **Target Release** | MVP (Version 1.0) |

---

## 1. Project Overview

The **Personalized Skill Gap Analysis and Learning Recommendation Platform** is a lightweight web application designed to help learners identify the gap between their current skills and the skill requirements of a chosen career role, discover targeted courses to close those gaps, and monitor their learning progress in one place.

Unlike traditional Learning Management Systems (LMS) that present identical course catalogs to every user, this platform uses deterministic, **rule-based matching** against predefined seed data (job roles, required skills, and curated courses) to deliver immediate, transparent, and personalized learning paths.

### 1.1 Team Roles and Module Ownership

To enable parallel, independent development with minimal blocking dependencies, each module has a single designated owner:

| Team Member | Role | Assigned Module / Responsibility |
| --- | --- | --- |
| **Purusouth** | Technical Lead | Architecture, Shared Data Model, API Contracts, Seed Data, Module Integration, DevOps & Deployment |
| **Sudharsan** | Developer | Module 1: Learner Profile Management |
| **Selva** | Developer | Module 2: Skill Gap Analysis |
| **Sowmiya** | Developer | Module 3: Learning Recommendation |
| **Praneesh** | Developer | Module 4: Progress Tracking & Module 5: Reports |

---

## 2. Problem Definition

Traditional Learning Management Systems follow a one-size-fits-all model:

1. **Lack of Personalization:** Learners with different backgrounds are presented with the same generic list of courses regardless of the skills they already possess.
2. **Unclear Career Alignment:** Learners often do not know exactly which skills are required for a specific target role or which skills they are missing.
3. **Wasted Learning Effort:** Learners spend time studying topics they already know or taking courses unrelated to their career goals.
4. **Fragmented Progress Visibility:** Learners lack a single, structured view connecting their current skills, missing skills, recommended courses, assessment performance, and overall readiness.

---

## 3. Proposed Solution

The platform addresses these problems through a structured, five-stage rule-based workflow:

1. **Profile Capture:** A learner enters basic personal details, selects their current skills, records any previously completed courses, and chooses **one active target career role**.
2. **Skill Gap Analysis:** The system compares the learner's current skills against the required skills defined for the selected target role, categorizes skills as **Matched** or **Missing**, and calculates a **Skill Coverage Percentage**.
3. **Course Recommendation:** For every missing skill, the system recommends matching courses from the predefined course catalog, showing skill mapping, course details, and difficulty level.
4. **Progress Tracking:** As the learner works through recommended courses, they update each course's status, progress percentage, and assessment score. Completing a course updates their completed courses and skill profile.
5. **Reporting:** A consolidated report presents the learner's current skills, missing skills, recommended courses, progress breakdown, and overall completion status.

### 3.1 Reference Example

- **Learner's Current Skills:** Python, SQL
- **Target Career Role:** Data Analyst
- **Required Skills for Data Analyst:** Python, SQL, Statistics, Power BI
- **System Output:**
  - **Matched Skills:** Python, SQL
  - **Missing Skills:** Statistics, Power BI
  - **Skill Coverage Percentage:** `50.00%` (2 matched out of 4 required)
  - **Recommended Courses:** Curated courses mapped specifically to *Statistics* and *Power BI*, displaying title, description, duration, and difficulty level.

---

## 4. Project Objectives

1. **Identify Skill Gaps Accurately:** Correctly classify 100% of a learner's skills against the selected target role's required skills using deterministic rule-based comparison.
2. **Deliver Relevant Recommendations:** Map every identified missing skill to one or more relevant courses from the predefined catalog, excluding courses for skills the learner already has.
3. **Track Learning Progress Clearly:** Enable learners to update course status, individual completion percentage, and assessment scores, with automatic aggregation of overall completion.
4. **Provide Actionable Reports:** Consolidate skill coverage, missing skills, recommended courses, and learning progress into a single readable report view.
5. **Support Independent Team Development:** Define clear module boundaries, inputs, outputs, and business rules so all five team members can build, test, and integrate their modules independently.
6. **Maintain Simplicity:** Deliver a clean, reliable, and maintainable MVP within academic project timelines without unnecessary AI/ML or enterprise LMS overhead.

---

## 5. Target Users and User Personas

### 5.1 Target Users

- University and college students preparing for internships or entry-level technical roles.
- Self-directed learners transitioning toward a specific career path.
- Academic evaluators / instructors reviewing student skill-gap workflows (read-only evaluation via the learner's report or demo account).

### 5.2 User Personas

#### Persona 1: Ananya — Final-Year Computer Science Student
- **Goal:** Prepare for an entry-level *Data Analyst* role before campus placements.
- **Current Skills:** Python, SQL.
- **Pain Point:** Overwhelmed by hundreds of online courses; unsure which topics are actually missing for her target role.
- **Platform Usage:** Creates her profile, runs a skill gap analysis against *Data Analyst*, follows recommended *Statistics* and *Power BI* courses, records quiz scores, and checks her report before interviews.

#### Persona 2: Karthik — Early-Career Graduate Switching Roles
- **Goal:** Move from general programming into a *Backend Developer* or *Frontend Developer* role.
- **Current Skills:** HTML, CSS, basic programming concepts.
- **Pain Point:** Starts random tutorials without measuring progress or knowing when he is ready.
- **Platform Usage:** Selects one active target role, views missing core skills, tracks course completion status from *Not Started* to *Completed*, and periodically reviews his coverage percentage.

#### Persona 3: Academic Reviewer / Evaluator (Secondary Persona)
- **Goal:** Verify that the application accurately matches skills, recommends relevant courses, and calculates metrics consistently.
- **Pain Point:** Needs transparent, reproducible results rather than opaque "black-box" recommendations.
- **Platform Usage:** Inspects the deterministic skill-gap output and generated report across seeded test scenarios.

---

## 6. Functional Requirements

> **Priority Key:** **P0** = Must have for MVP core workflow; **P1** = Required for complete MVP experience.

### 6.0 Shared Platform Foundation & Integration *(Owner: Purusouth)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-SYS-01** | The system shall provide basic learner account registration and login using email and password (or a simplified seeded learner selector for local demo environments if configured). | P0 |
| **FR-SYS-02** | The system shall store predefined seed data for **job roles** (at least 4 roles), **skills** (canonical list with unique IDs), **role-to-skill mappings**, and **learning courses** (at least 2 courses per role's missing-skill coverage where practical, minimum 1 course per skill). | P0 |
| **FR-SYS-03** | The system shall expose consistent, documented interface contracts (API/service schemas) so each module can be developed and tested with mock data independently. | P0 |
| **FR-SYS-04** | The system shall enforce consistent error responses and HTTP/service status codes across all modules. | P0 |
| **FR-SYS-05** | The system shall protect learner data by restricting profile, progress, and report access to the authenticated learner session. | P1 |

**Acceptance Criteria (Shared Foundation):**
- Seed data loads idempotently without creating duplicate roles, skills, or courses.
- Every skill required by any seeded job role has at least one mapped course in the seed catalog.
- Each developer can run and test their assigned module using the agreed schema and seed data.

---

### 6.1 Module 1: Learner Profile Management *(Owner: Sudharsan)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-PRO-01** | The learner shall be able to create and update basic profile information: full name, email (read-only after registration), education level/department (optional), and short bio (optional). | P0 |
| **FR-PRO-02** | The learner shall be able to add and remove current skills by selecting from the predefined canonical skill list. | P0 |
| **FR-PRO-03** | The learner shall be able to select and update **exactly one active target career role** from the predefined job roles list. | P0 |
| **FR-PRO-04** | The learner shall be able to view and record previously completed courses from the predefined course catalog. | P0 |
| **FR-PRO-05** | The system shall prevent duplicate skills and duplicate completed course entries in the learner's profile. | P0 |
| **FR-PRO-06** | The system shall allow the learner to view their complete profile summary on a single page. | P1 |

**Acceptance Criteria (Module 1):**
- Saving valid profile changes persists data and displays a confirmation message.
- Attempting to save without a required field (full name or target role when finalizing profile) displays a clear inline validation error.
- Adding the same skill twice is prevented or ignored without creating duplicate records.
- Changing the active target role updates the stored `target_role_id` so downstream modules immediately use the new role.
- Module 1 exposes a read endpoint/contract returning `learner_id`, basic info, `current_skills[]`, `target_role_id`, and `completed_course_ids[]`.

---

### 6.2 Module 2: Skill Gap Analysis *(Owner: Selva)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-GAP-01** | The system shall retrieve the learner's current skills and active target role's required skills. | P0 |
| **FR-GAP-02** | The system shall compare current skills against required skills using exact, canonical skill matching (case-insensitive normalization if names are ever compared). | P0 |
| **FR-GAP-03** | The system shall categorize every required skill as either **Matched** or **Missing**. | P0 |
| **FR-GAP-04** | The system shall calculate the **Skill Coverage Percentage** using the defined formula in Business Rules (`BR-04`). | P0 |
| **FR-GAP-05** | The system shall display the target role name, total required skills count, matched skills list, missing skills list, and skill coverage percentage. | P0 |
| **FR-GAP-06** | The system shall handle edge cases gracefully: (a) no target role selected, (b) zero current skills (`0.00%` coverage), and (c) all required skills matched (`100.00%` coverage). | P0 |
| **FR-GAP-07** | The analysis shall always compute fresh results whenever the learner's skills or target role change (no stale cached gap results). | P1 |

**Acceptance Criteria (Module 2):**
- Given current skills `[Python, SQL]` and target role *Data Analyst* requiring `[Python, SQL, Statistics, Power BI]`, the output strictly returns Matched: `[Python, SQL]`, Missing: `[Statistics, Power BI]`, Coverage: `50.00%`.
- Extra learner skills that are not required by the target role are **not** counted toward coverage percentage and do **not** push coverage above `100.00%`.
- When all required skills are matched, the UI displays a clear "All required skills matched" message with `100.00%` coverage and an empty missing-skills list.
- When no target role is set, the module prompts the learner to select a target role in Learner Profile instead of throwing an error.

---

### 6.3 Module 3: Learning Recommendation *(Owner: Sowmiya)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-REC-01** | The system shall accept the list of missing skills from Module 2 (Skill Gap Analysis) and retrieve all active courses mapped to those skills from the predefined course catalog. | P0 |
| **FR-REC-02** | The system shall exclude courses that the learner has already marked as completed. | P0 |
| **FR-REC-03** | The system shall exclude courses mapped only to skills the learner already possesses. | P0 |
| **FR-REC-04** | Each recommended course card/item shall display: course title, description, mapped skill(s), difficulty level (`Beginner`, `Intermediate`, `Advanced`), and estimated duration (hours). | P0 |
| **FR-REC-05** | The system shall deduplicate recommendations if a single course maps to multiple missing skills, displaying all relevant missing skills it covers. | P1 |
| **FR-REC-06** | The learner shall be able to filter or sort recommended courses by difficulty level or missing skill. | P1 |
| **FR-REC-07** | When there are zero missing skills, the module shall display a clear empty-state message confirming no additional courses are currently required. | P0 |

**Acceptance Criteria (Module 3):**
- For missing skills `[Statistics, Power BI]`, every returned course maps to at least one of those two skills.
- No course mapped solely to `[Python]` or `[SQL]` appears in recommendations.
- No already-completed course appears in recommendations.
- Filtering by `Beginner` displays only beginner-level courses from the current recommendation list.
- Every displayed course includes title, description, mapped skill(s), difficulty level, and estimated duration.

---

### 6.4 Module 4: Progress Tracking *(Owner: Praneesh)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-TRK-01** | The learner shall be able to view all recommended/enrolled courses along with their current status (`Not Started`, `In Progress`, `Completed`). | P0 |
| **FR-TRK-02** | The learner shall be able to update a course's status and individual completion percentage (`0` to `100`). | P0 |
| **FR-TRK-03** | The learner shall be able to record and update an assessment score (`0` to `100`) for any course. | P0 |
| **FR-TRK-04** | The system shall enforce status and score consistency rules defined in Business Rules (`BR-06` to `BR-09`). | P0 |
| **FR-TRK-05** | The system shall calculate and display each course's completion percentage and the learner's **Overall Course Completion Percentage** across their active recommended courses (`BR-05`). | P0 |
| **FR-TRK-06** | When a course transitions to `Completed`, the system shall record the completion timestamp, add the course to the learner's completed courses, and add its mapped skill(s) to the learner's current skills (without duplicates). | P0 |
| **FR-TRK-07** | The system shall persist every status, progress, and assessment score update so changes remain visible after page reload. | P0 |

**Acceptance Criteria (Module 4):**
- Attempting to enter an assessment score below `0` or above `100` is rejected with a validation message.
- Marking a course as `Completed` requires a passing assessment score (`>= 60`), automatically sets course progress to `100%`, and records a completion date.
- Marking a course as `Not Started` sets course progress to `0%`.
- Completing a course mapped to `Statistics` immediately makes `Statistics` appear in the learner's current skills and increases Skill Coverage Percentage in Module 2.
- Overall Course Completion Percentage updates immediately when any course status changes.

---

### 6.5 Module 5: Reports *(Owner: Praneesh)*

| ID | Requirement | Priority |
| --- | --- | --- |
| **FR-RPT-01** | The system shall generate a consolidated learner report displaying: learner name, active target role, and report generation timestamp. | P0 |
| **FR-RPT-02** | The report shall display the learner's **current skills** (clearly distinguishing matched vs. extra skills if present). | P0 |
| **FR-RPT-03** | The report shall display the learner's **missing skills** and **Skill Coverage Percentage**. | P0 |
| **FR-RPT-04** | The report shall display the list of **recommended courses** with their mapped skill(s), difficulty level, and estimated duration. | P0 |
| **FR-RPT-05** | The report shall display **learning progress and completion status** for each tracked course (status, progress %, assessment score) plus the overall course completion percentage. | P0 |
| **FR-RPT-06** | The report shall provide a print-friendly layout (browser print / Save as PDF support via CSS print styles). | P1 |
| **FR-RPT-07** | The report shall be strictly read-only and derived directly from the latest data in Modules 1–4. | P0 |

**Acceptance Criteria (Module 5):**
- The report page loads without errors for a newly registered learner with zero skills, a learner with partial coverage, and a learner with `100.00%` coverage.
- Every metric on the report (matched count, missing count, coverage %, overall completion %, assessment scores) matches the exact values displayed in Modules 2, 3, and 4.
- Updating a skill or completing a course is reflected the next time the report is opened or refreshed.

---

## 7. Non-Functional Requirements

| Category | ID | Requirement |
| --- | --- | --- |
| **Performance** | NFR-01 | Skill gap analysis, recommendations, and report generation shall complete in under **2 seconds** under normal academic demo load (up to 50 concurrent users and seeded catalog of up to 100 skills / 200 courses). |
| **Usability** | NFR-02 | The interface shall use clear navigation across all five modules with responsive layouts usable on desktop (1280px+) and tablet/mobile viewports (375px+). |
| **Reliability** | NFR-03 | All validated user data (profile, skills, target role, course progress, assessment scores) shall persist reliably in the database with no silent data loss. |
| **Security** | NFR-04 | Passwords (if authentication is enabled) shall be stored hashed (e.g., bcrypt/Argon2), never in plaintext. Inputs shall be validated and parameterized to prevent SQL injection and XSS. |
| **Maintainability** | NFR-05 | Code shall be organized into clean, decoupled module folders matching team ownership, with consistent naming conventions and API documentation. |
| **Portability** | NFR-06 | The application shall run locally using documented setup steps and standard cross-platform tooling, requiring no proprietary cloud services. |
| **Accessibility** | NFR-07 | Color coding (e.g., green for Matched, red/amber for Missing) shall always be paired with text labels so meaning does not rely solely on color. |
| **Compatibility** | NFR-08 | The web application shall support the latest stable versions of Google Chrome, Microsoft Edge, and Mozilla Firefox. |

---

## 8. User Stories with Acceptance Criteria

### Module 1: Learner Profile
- **US-01:** *As a learner, I want to create my profile with my current skills and select a target career role so that the platform can personalize my experience.*
  - **Given** I am logged in and have not set up my profile, **when** I enter my full name, select `Python` and `SQL`, choose `Data Analyst` as my target role, and click Save, **then** my profile is persisted and displayed with zero duplicate entries.
- **US-02:** *As a learner, I want to update my target role later so that I can explore a different career path.*
  - **Given** my active target role is `Data Analyst`, **when** I change it to `Backend Developer` and save, **then** my old role is replaced and subsequent analyses evaluate skills against `Backend Developer`.

### Module 2: Skill Gap Analysis
- **US-03:** *As a learner, I want to see which required skills I already have and which ones I am missing so that I know where to focus my study time.*
  - **Given** I know `Python` and `SQL` and target `Data Analyst` (requiring `Python`, `SQL`, `Statistics`, `Power BI`), **when** I open Skill Gap Analysis, **then** I see `Python` and `SQL` under Matched, `Statistics` and `Power BI` under Missing, and `50.00%` skill coverage.
- **US-04:** *As a learner with all required skills, I want confirmation that I have no skill gaps for my target role.*
  - **Given** my current skills include every required skill for `Data Analyst`, **when** I run Skill Gap Analysis, **then** I see `100.00%` coverage and a message stating no skills are missing.

### Module 3: Learning Recommendation
- **US-05:** *As a learner, I want course recommendations tailored strictly to my missing skills so that I do not waste time on skills I already know.*
  - **Given** my missing skills are `Statistics` and `Power BI`, **when** I view Learning Recommendations, **then** only uncompleted courses mapped to `Statistics` and/or `Power BI` are displayed, with title, description, mapped skill(s), difficulty level, and estimated duration.
- **US-06:** *As a learner, I want to filter recommended courses by difficulty level so that I can start with courses suited to my comfort level.*
  - **Given** recommended courses span `Beginner` and `Intermediate` levels, **when** I select the `Beginner` filter, **then** only `Beginner` courses are shown.

### Module 4: Progress Tracking
- **US-07:** *As a learner, I want to update my course status and assessment score so that I can keep an accurate record of my learning.*
  - **Given** I am taking a recommended course mapped to `Statistics`, **when** I change its status to `In Progress`, **then** its progress updates and persists after refreshing the page.
- **US-08:** *As a learner, I want completing a course to update my skill profile so that my skill gap shrinks automatically.*
  - **Given** I enter an assessment score of `82` for a course mapped to `Statistics` and mark it `Completed`, **when** I save, **then** the course progress becomes `100%`, `Statistics` is added to my current skills, and my `Data Analyst` skill coverage increases from `50.00%` to `75.00%`.

### Module 5: Reports
- **US-09:** *As a learner, I want a single consolidated report showing my skills, gaps, recommendations, and progress so that I can review or print my readiness summary.*
  - **Given** I have an active target role and tracked courses, **when** I open the Reports page, **then** I see my current skills, missing skills, skill coverage percentage, recommended courses, course statuses, assessment scores, and overall completion percentage on one print-friendly page.

---

## 9. Application Workflows

### 9.1 End-to-End Learner Journey

```mermaid
flowchart TD
    A[Register / Log In] --> B[Create or Update Learner Profile]
    B --> C[Select Current Skills & 1 Active Target Role]
    C --> D[Run Skill Gap Analysis]
    D --> E{Any Missing Skills?}
    E -- No --> F[Show 100% Coverage & Completion Summary]
    E -- Yes --> G[View Recommended Courses for Missing Skills]
    G --> H[Track Course Status & Assessment Score]
    H --> I{Score >= 60 & Marked Completed?}
    I -- No --> H
    I -- Yes --> J[Update Completed Courses & Add Mapped Skill]
    J --> D
    F --> K[View / Print Consolidated Report]
    H --> K
```

### 9.2 Module Integration Data Flow

```mermaid
flowchart LR
    SD[(Seed Data: Roles, Skills, Courses)] --> M1[Module 1: Learner Profile]
    SD --> M2[Module 2: Skill Gap Analysis]
    SD --> M3[Module 3: Learning Recommendation]
    M1 -->|current_skills, target_role_id, completed_course_ids| M2
    M2 -->|missing_skills, matched_skills, coverage_pct| M3
    M1 -->|completed_course_ids| M3
    M3 -->|recommended_courses| M4[Module 4: Progress Tracking]
    M4 -->|completed course + mapped skill| M1
    M1 --> M5[Module 5: Reports]
    M2 --> M5
    M3 --> M5
    M4 --> M5
```

### 9.3 Course Status State Transitions

```mermaid
stateDiagram-v2
    [*] --> NotStarted: Course recommended / tracked
    NotStarted --> InProgress: Learner starts course (progress 1-99%, default 50%)
    InProgress --> NotStarted: Learner resets progress (progress 0%)
    InProgress --> Completed: Assessment score >= 60 (progress 100%)
    NotStarted --> Completed: Assessment score >= 60 (progress 100%)
    Completed --> Completed: Assessment score may be updated if >= 60
```

---

## 10. Input and Output Requirements

Defining explicit inputs and outputs allows all five team members to develop independently against agreed contracts.

### 10.1 Seed Data Entities *(Managed by Purusouth)*

| Entity | Required Fields |
| --- | --- |
| **Skill** | `skill_id`, `skill_name` (unique, canonical), `category` (optional) |
| **JobRole** | `role_id`, `role_name` (unique), `description`, `required_skill_ids[]` |
| **Course** | `course_id`, `title`, `description`, `difficulty_level` (`Beginner` \| `Intermediate` \| `Advanced`), `estimated_hours`, `mapped_skill_ids[]` |

### 10.2 Module Interface Contracts

| Module | Inputs | Outputs |
| --- | --- | --- |
| **Module 1: Learner Profile** | `full_name`, `email`, `education_level` (opt), `bio` (opt), `current_skill_ids[]`, `target_role_id`, `completed_course_ids[]` | Validated learner profile object; unique list of `current_skill_ids[]`; active `target_role_id`; `completed_course_ids[]` |
| **Module 2: Skill Gap Analysis** | `learner_id` (fetches `current_skill_ids[]`, `target_role_id`, and role's `required_skill_ids[]`) | `target_role_name`, `total_required_count`, `matched_skills[]`, `missing_skills[]`, `extra_skills[]`, `skill_coverage_pct` |
| **Module 3: Learning Recommendation** | `missing_skill_ids[]`, `completed_course_ids[]`, optional filters (`difficulty_level`, `skill_id`) | Deduplicated list of recommended `courses[]`, each including `course_id`, `title`, `description`, `difficulty_level`, `estimated_hours`, `matched_missing_skills[]` |
| **Module 4: Progress Tracking** | `learner_id`, `course_id`, `status`, `progress_pct` (0–100), `assessment_score` (0–100 or null) | Updated course progress record, `completed_at` timestamp (when completed), `overall_completion_pct`, and sync trigger to Module 1 on completion |
| **Module 5: Reports** | `learner_id` (aggregates outputs from Modules 1–4) | Structured report payload containing learner details, target role, `generated_at`, current skills, missing skills, `skill_coverage_pct`, recommended courses, tracked course statuses/scores, and `overall_completion_pct` |

---

## 11. Business Rules

| ID | Rule Definition |
| --- | --- |
| **BR-01** | **Single Active Target Role:** A learner may have at most **one** active target career role at any time in the MVP. Selecting a new role replaces the previous active role. |
| **BR-02** | **Canonical Skill Matching:** Skill comparison is strictly rule-based using canonical `skill_id` values (and case-insensitive trimmed matching if displaying or seeding by name). Partial/fuzzy matching and AI/ML similarity scoring are not used. |
| **BR-03** | **Unique Records:** A learner profile cannot contain duplicate skills or duplicate completed courses. Duplicate entries are prevented at validation and database levels. |
| **BR-04** | **Skill Coverage Percentage Formula:** `Skill Coverage (%) = (Matched Required Skills / Total Required Skills for Target Role) × 100`, rounded to **2 decimal places** (e.g., `50.00%`, `66.67%`). Extra skills not required by the target role are excluded from both numerator and denominator. If total required skills is 0, coverage is `0.00%`. |
| **BR-05** | **Overall Course Completion Percentage Formula:** `Overall Completion (%) = (Completed Tracked Courses for Current Target Role / Total Recommended + Completed Target-Role Courses) × 100`, rounded to **2 decimal places**. If there are zero courses to track (e.g., all skills already matched with no target courses tracked), display `100.00%` if skill coverage is `100.00%`, otherwise `0.00%`. |
| **BR-06** | **Course Status Values:** Allowed course statuses are strictly: `Not Started`, `In Progress`, and `Completed`. |
| **BR-07** | **Individual Course Progress Rules:** `Not Started` automatically sets `progress_pct = 0`. `In Progress` allows an integer from `1` to `99` (defaults to `50` when first switched to `In Progress`). `Completed` automatically sets `progress_pct = 100`. |
| **BR-08** | **Assessment Score Rules:** Assessment scores must be integers between `0` and `100` (inclusive), or blank (`null`) when not yet taken. A course can only transition to `Completed` if an assessment score of **at least `60`** is recorded. |
| **BR-09** | **Completion Sync Rule:** When a course transitions to `Completed`, the system records `completed_at`, adds the course to `completed_course_ids[]`, and adds all of its mapped skill(s) to the learner's `current_skill_ids[]` (ignoring duplicates). |
| **BR-10** | **Manual Skill Removal:** If a learner manually removes a skill from their profile, Skill Gap Analysis immediately treats that skill as missing again. Historical course completion records remain intact for audit accuracy. |
| **BR-11** | **Recommendation Filtering:** Only courses mapped to at least one **missing** skill and **not** already in `completed_course_ids[]` are recommended. |
| **BR-12** | **Rounding Consistency:** All displayed percentages across Modules 2, 4, and 5 shall be rounded to **2 decimal places** using standard half-up rounding. |

---

## 12. Assumptions and Constraints

### 12.1 Assumptions

1. Learners have honest self-reporting intent when entering their current skills and assessment scores.
2. Predefined seed data accurately reflects reasonable entry-level skill requirements for each included job role (e.g., Data Analyst, Frontend Developer, Backend Developer, Full-Stack Developer).
3. Every skill required by any seeded role is mapped to at least one seeded course.
4. Team members have access to the agreed shared Git repository and local development environment.

### 12.2 Constraints

1. **Academic Timeline:** Must be delivered within the semester/project schedule by a team of 5 student developers.
2. **No AI/ML Models:** Recommendations and skill matching must remain strictly rule-based and deterministic.
3. **Static Initial Catalog:** Job roles, required skills, and courses are loaded via seed data rather than an admin CMS UI or external course API scraping.
4. **Budget:** Only free, open-source tools, libraries, and local/free-tier hosting may be used.
5. **Single Active Role:** Supporting multiple concurrent target roles is out of scope for MVP.

---

## 13. MVP Scope

The following items define the complete, committed scope for Version 1.0 (MVP):

1. Basic learner authentication/session setup and predefined seed data (roles, skills, courses, mappings).
2. **Learner Profile Management:** Personal info, current skills CRUD, 1 active target role selection, completed courses tracking.
3. **Skill Gap Analysis:** Rule-based comparison, matched/missing/extra skill categorization, Skill Coverage Percentage calculation.
4. **Learning Recommendation:** Missing-skill course lookup, exclusion of completed/already-known-skill courses, deduplication, course details & difficulty display, basic skill/difficulty filtering.
5. **Progress Tracking:** Status updates (`Not Started`, `In Progress`, `Completed`), individual course progress %, assessment score entry (0–100 with ≥ 60 passing rule), overall completion %, completion sync to profile.
6. **Reports:** Consolidated read-only report view covering current skills, missing skills, coverage %, recommended courses, progress & scores, and print-friendly styling.
7. Documentation (README, API/module contract notes, seed data documentation, test cases).

---

## 14. Features Explicitly Excluded from Version 1.0 (Out of Scope)

To prevent scope creep and keep the MVP achievable for a five-student team, the following features are **explicitly excluded**:

- AI/ML-based recommendations, NLP resume parsing, or semantic/fuzzy skill matching.
- Payment gateways, subscriptions, pricing tiers, or paid course marketplaces.
- Social networking features (feeds, friends, likes, comments, leaderboards, forums).
- Real-time chat, messaging, or mentor-learner communication tools.
- Course completion certificates, digital badges, or blockchain verification.
- Video hosting, live streaming, or embedded interactive coding IDEs.
- Built-in online quiz/exam engine (scores are recorded directly in Progress Tracking).
- Multiple simultaneous active target career roles per learner.
- Full Enterprise Admin Panel / CMS for managing roles, skills, and courses through the UI (seed data files/scripts are used instead).
- External third-party LMS integrations or automated web scraping of platforms like Coursera/Udemy.
- Email/SMS notifications, password-reset email flows, or push notifications.
- Native mobile applications (iOS/Android).

---

## 15. Success Criteria

### 15.1 Product & Functional Success Criteria

- 100% of **P0** functional requirements pass acceptance testing across all five modules.
- The reference scenario (*Data Analyst*: learner with `Python`, `SQL` → Missing: `Statistics`, `Power BI`, Coverage: `50.00%`, targeted recommendations, completing a `Statistics` course with score ≥ 60 → Coverage becomes `75.00%`) works end-to-end without manual intervention or page hacks.
- Zero critical/blocker defects remain in skill matching, percentage calculations, or data persistence.
- Report output matches live data across Modules 1–4 with 100% numerical consistency.

### 15.2 Team & Academic Delivery Criteria

- Each of the 5 team members independently develops, demonstrates, and explains their assigned module/responsibilities.
- All modules integrate cleanly through the agreed interface contracts without breaking existing features.
- Complete setup instructions allow an evaluator to launch the application with seeded data on a fresh machine.

---

## 16. Expected Final Deliverables

1. **Product Requirements Document (`PRD.md`)** — This document, reviewed and agreed upon by all team members.
2. **Architecture & Interface Specification** — System design diagram, database schema, and module contract definitions *(Purusouth)*.
3. **Seed Data Package** — Structured seed files containing job roles, canonical skills, role-to-skill mappings, and curated learning courses *(Purusouth, with input from team)*.
4. **Integrated MVP Web Application** — Working implementation of all five modules with persistent storage.
5. **Module-Level & End-to-End Test Cases** — Documented test scenarios verifying acceptance criteria, formulas (`BR-04`, `BR-05`), and edge cases.
6. **Project README & Deployment Guide** — Clear local setup, run, seed, and demo instructions.
7. **Academic Presentation & Live Demo** — End-to-end walkthrough of the reference scenario and individual module contributions.

---

## 17. Pre-Sign-Off Review Checklist

This PRD has been reviewed against the following quality gates:

- **Scope Creep Check:** No enterprise LMS features, AI/ML models, payments, chat, social features, certificates, or admin CMS dashboards are included in MVP scope.
- **Consistency Check:** Skill matching rules (`BR-02`), percentage rounding (`BR-12`), course statuses (`BR-06`), completion thresholds (`BR-08`), and profile sync behavior (`BR-09`) are aligned across Functional Requirements, User Stories, Workflows, and Acceptance Criteria.
- **Complexity Check:** Every requirement uses simple, deterministic CRUD and set-comparison logic suitable for a five-student academic team.
- **Independence Check:** Each module has explicit inputs, outputs, and ownership so Sudharsan, Selva, Sowmiya, and Praneesh can build and test in parallel while Purusouth manages architecture, seed data, integration, and DevOps.
