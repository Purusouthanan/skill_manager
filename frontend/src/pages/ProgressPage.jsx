import { useCallback, useEffect, useState } from "react";
import {
  fetchProgress,
  updateCourseProgress,
  upsertCourseAssessment,
} from "../api/progressApi";
import { fetchRecommendations } from "../api/recommendationApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const STATUS_OPTIONS = ["Not Started", "In Progress", "Completed"];

export default function ProgressPage() {
  const { user } = useAuth();
  const learnerId = user?.learner_id;

  const [progressData, setProgressData] = useState(null);
  const [recommendedCourses, setRecommendedCourses] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [loading, setLoading] = useState(true);
  const [savingCourseId, setSavingCourseId] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const loadProgress = useCallback(async () => {
    if (!learnerId) return;
    setLoading(true);
    setError(null);
    try {
      const [prog, rec] = await Promise.all([
        fetchProgress(learnerId),
        fetchRecommendations(learnerId).catch((err) => {
          if (err?.code === "TARGET_ROLE_NOT_SET") return { recommended_courses: [] };
          throw err;
        }),
      ]);
      setProgressData(prog);
      const recs = rec?.recommended_courses || [];
      setRecommendedCourses(recs);

      const trackedIds = new Set((prog?.items || []).map((i) => i.course_id));
      const initialDrafts = {};
      (prog?.items || []).forEach((item) => {
        initialDrafts[item.course_id] = {
          status: item.status,
          progress_pct: String(item.progress_pct),
          assessment_score:
            item.assessment_score !== null && item.assessment_score !== undefined
              ? String(item.assessment_score)
              : "",
        };
      });
      recs.forEach((course) => {
        if (!trackedIds.has(course.course_id)) {
          initialDrafts[course.course_id] = {
            status: "Not Started",
            progress_pct: "0",
            assessment_score: "",
          };
        }
      });
      setDrafts(initialDrafts);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [learnerId]);

  useEffect(() => {
    loadProgress();
  }, [loadProgress]);

  const updateDraft = (courseId, field, value) => {
    setDrafts((prev) => {
      const current = prev[courseId] || {
        status: "Not Started",
        progress_pct: "0",
        assessment_score: "",
      };
      const next = { ...current, [field]: value };
      if (field === "status") {
        if (value === "Not Started") next.progress_pct = "0";
        if (value === "In Progress" && (Number(current.progress_pct) <= 0 || Number(current.progress_pct) >= 100)) {
          next.progress_pct = "50";
        }
        if (value === "Completed") next.progress_pct = "100";
      }
      return { ...prev, [courseId]: next };
    });
  };

  const handleSaveCourse = async (courseId, existingStatus) => {
    const draft = drafts[courseId];
    if (!draft) return;

    setError(null);
    setNotice("");

    const scoreRaw = draft.assessment_score.trim();
    let parsedScore = null;
    if (scoreRaw !== "") {
      parsedScore = Number(scoreRaw);
      if (!Number.isInteger(parsedScore) || parsedScore < 0 || parsedScore > 100) {
        setError("Assessment score must be an integer between 0 and 100 (BR-08).");
        return;
      }
    }

    if (draft.status === "Completed" && (parsedScore === null || parsedScore < 60)) {
      setError(
        "A passing assessment score of at least 60 is required before marking a course as Completed (BR-08)."
      );
      return;
    }

    const progressPct =
      draft.status === "Not Started"
        ? 0
        : draft.status === "Completed"
          ? 100
          : Number(draft.progress_pct);

    if (
      draft.status === "In Progress" &&
      (!Number.isInteger(progressPct) || progressPct < 1 || progressPct > 99)
    ) {
      setError("In Progress courses must have a progress percentage between 1 and 99 (BR-07).");
      return;
    }

    setSavingCourseId(courseId);
    try {
      // Save assessment first so completion validation sees the new score immediately.
      if (parsedScore !== null) {
        await upsertCourseAssessment(learnerId, courseId, parsedScore);
      }
      if (existingStatus !== "Completed" || draft.status === "Completed") {
        await updateCourseProgress(learnerId, courseId, {
          status: draft.status,
          progress_pct: progressPct,
        });
      }
      await loadProgress();
      setNotice(
        draft.status === "Completed"
          ? "Course marked Completed (100%) and mapped skills synced to your profile!"
          : "Course progress saved."
      );
    } catch (err) {
      setError(err);
    } finally {
      setSavingCourseId(null);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading progress tracker..." />;
  }

  // Merge tracked courses with untracked recommended courses (no duplicates)
  const trackedById = new Map(
    (progressData?.items || []).map((item) => [item.course_id, item])
  );
  const combinedCourses = [...(progressData?.items || [])];
  recommendedCourses.forEach((rec) => {
    if (!trackedById.has(rec.course_id)) {
      combinedCourses.push({
        progress_id: null,
        course_id: rec.course_id,
        title: rec.title,
        description: rec.description,
        difficulty_level: rec.difficulty_level,
        estimated_hours: rec.estimated_hours,
        mapped_skills: rec.matched_missing_skills || [],
        status: "Not Started",
        progress_pct: 0,
        assessment_score: null,
        completed_at: null,
      });
    }
  });

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Progress Tracking</h1>
          <p className="page-subtitle">
            Update course status, progress percentage, and assessment scores (passing score ≥ 60).
          </p>
        </div>
        <button type="button" className="btn btn-secondary" onClick={loadProgress}>
          Refresh
        </button>
      </div>

      <ErrorBanner error={error} onDismiss={() => setError(null)} />
      {notice && (
        <div className="alert alert-success" role="status">
          <div className="alert-body">{notice}</div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setNotice("")}>
            Dismiss
          </button>
        </div>
      )}

      <section className="card">
        <ProgressBar
          value={progressData?.overall_completion_pct || 0}
          label="Overall Course Completion Percentage (BR-05)"
        />
        <p className="muted spacer-top-sm">
          {progressData?.completed_count || 0} completed of{" "}
          {progressData?.total_tracked_count || 0} tracked course(s).
        </p>
      </section>

      {combinedCourses.length === 0 ? (
        <EmptyState
          title="No Courses to Track Yet"
          message="Select a target role and view your recommended courses to begin tracking progress."
          actionLabel="View Recommendations"
          actionTo="/recommendations"
        />
      ) : (
        <div className="stack">
          {combinedCourses.map((item) => {
            const draft = drafts[item.course_id] || {
              status: item.status,
              progress_pct: String(item.progress_pct),
              assessment_score:
                item.assessment_score !== null && item.assessment_score !== undefined
                  ? String(item.assessment_score)
                  : "",
            };
            const isCompleted = item.status === "Completed";

            return (
              <section key={item.course_id} className="card progress-card">
                <div className="progress-card-header">
                  <div>
                    <div className="course-meta-inline">
                      <StatusBadge label={item.status} />
                      {item.difficulty_level && (
                        <StatusBadge label={item.difficulty_level} />
                      )}
                      {item.estimated_hours && (
                        <span className="muted">
                          {Number(item.estimated_hours).toFixed(1)} hrs
                        </span>
                      )}
                    </div>
                    <h2>{item.title}</h2>
                    {item.mapped_skills?.length > 0 && (
                      <div className="tag-list">
                        {item.mapped_skills.map((skill) => (
                          <SkillTag
                            key={skill.skill_id}
                            name={skill.skill_name}
                            variant="neutral"
                          />
                        ))}
                      </div>
                    )}
                  </div>

                  {item.completed_at && (
                    <span className="muted">
                      Completed on {new Date(item.completed_at).toLocaleDateString()}
                    </span>
                  )}
                </div>

                <div className="progress-controls">
                  <div className="form-group">
                    <label htmlFor={`status-${item.course_id}`}>Status</label>
                    <select
                      id={`status-${item.course_id}`}
                      value={draft.status}
                      disabled={isCompleted}
                      onChange={(e) =>
                        updateDraft(item.course_id, "status", e.target.value)
                      }
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group">
                    <label htmlFor={`pct-${item.course_id}`}>Progress (%)</label>
                    <input
                      id={`pct-${item.course_id}`}
                      type="number"
                      min="0"
                      max="100"
                      value={draft.progress_pct}
                      disabled={draft.status !== "In Progress" || isCompleted}
                      onChange={(e) =>
                        updateDraft(item.course_id, "progress_pct", e.target.value)
                      }
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor={`score-${item.course_id}`}>
                      Assessment Score (0–100)
                    </label>
                    <input
                      id={`score-${item.course_id}`}
                      type="number"
                      min="0"
                      max="100"
                      placeholder="Not taken"
                      value={draft.assessment_score}
                      onChange={(e) =>
                        updateDraft(
                          item.course_id,
                          "assessment_score",
                          e.target.value
                        )
                      }
                    />
                  </div>

                  <div className="progress-save-wrap">
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={savingCourseId === item.course_id}
                      onClick={() => handleSaveCourse(item.course_id, item.status)}
                    >
                      {savingCourseId === item.course_id ? "Saving..." : "Save Update"}
                    </button>
                  </div>
                </div>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
