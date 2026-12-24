import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractErrorMessage } from "../api/client";
import {
  getProgress,
  updateCourseAssessment,
  updateCourseProgress,
} from "../api/progressApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const STATUS_OPTIONS = ["Not Started", "In Progress", "Completed"];

export default function ProgressPage() {
  const { learner } = useAuth();
  const [data, setData] = useState(null);
  const [drafts, setDrafts] = useState({});
  const [newCourseId, setNewCourseId] = useState("");
  const [loading, setLoading] = useState(true);
  const [busyCourseId, setBusyCourseId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const syncDrafts = (items) => {
    const next = {};
    for (const item of items || []) {
      next[item.course_id] = {
        status: item.status,
        progress_pct: String(item.progress_pct),
        score: item.assessment_score !== null && item.assessment_score !== undefined ? String(item.assessment_score) : "",
      };
    }
    setDrafts(next);
  };

  const loadProgress = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await getProgress(learner.learner_id);
      setData(result);
      syncDrafts(result.items);
    } catch (err) {
      setError(
        err?.response?.status === 404
          ? "Progress Tracking API (/api/v1/learners/{id}/progress) is not yet mounted in app/main.py."
          : extractErrorMessage(err, "Failed to load course progress.")
      );
    } finally {
      setLoading(false);
    }
  }, [learner.learner_id]);

  useEffect(() => {
    loadProgress();
  }, [loadProgress]);

  const setDraftField = (courseId, field, value) => {
    setDrafts((prev) => ({
      ...prev,
      [courseId]: {
        ...(prev[courseId] || { status: "Not Started", progress_pct: "0", score: "" }),
        [field]: value,
      },
    }));
  };

  const handleSaveProgress = async (courseId) => {
    const draft = drafts[courseId];
    if (!draft) return;
    setError("");
    setSuccess("");
    setBusyCourseId(courseId);
    try {
      const payload = { status: draft.status };
      if (draft.status === "In Progress" && draft.progress_pct !== "") {
        payload.progress_pct = Number(draft.progress_pct);
      }
      await updateCourseProgress(learner.learner_id, courseId, payload);
      await loadProgress();
      setSuccess(
        draft.status === "Completed"
          ? "Course marked Completed! Mapped skills have been synchronized to your profile."
          : "Course progress updated."
      );
    } catch (err) {
      setError(extractErrorMessage(err, "Could not update course progress."));
    } finally {
      setBusyCourseId(null);
    }
  };

  const handleSaveScore = async (courseId) => {
    const draft = drafts[courseId];
    if (!draft || draft.score === "") {
      setError("Please enter an assessment score between 0 and 100.");
      return;
    }
    const numeric = Number(draft.score);
    if (!Number.isInteger(numeric) || numeric < 0 || numeric > 100) {
      setError("Assessment score must be an integer between 0 and 100.");
      return;
    }
    setError("");
    setSuccess("");
    setBusyCourseId(courseId);
    try {
      await updateCourseAssessment(learner.learner_id, courseId, numeric);
      await loadProgress();
      setSuccess(`Assessment score (${numeric}) saved.`);
    } catch (err) {
      setError(extractErrorMessage(err, "Could not save assessment score."));
    } finally {
      setBusyCourseId(null);
    }
  };

  const handleTrackById = async (event) => {
    event.preventDefault();
    if (!newCourseId) return;
    setError("");
    setSuccess("");
    setBusyCourseId(Number(newCourseId));
    try {
      await updateCourseProgress(learner.learner_id, Number(newCourseId), {
        status: "In Progress",
      });
      setNewCourseId("");
      await loadProgress();
      setSuccess("Course added to your progress tracker (defaulted to 50% In Progress).");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusyCourseId(null);
    }
  };

  if (loading) {
    return <LoadingSpinner message="Loading learning progress..." />;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Progress Tracking</h1>
          <p className="page-subtitle">
            Update course status, completion percentage, and assessment scores (passing score: 60+).
          </p>
        </div>
        <Link to="/recommendations" className="btn btn-secondary">
          Browse Recommendations
        </Link>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />
      <ErrorBanner message={success} variant="success" onDismiss={() => setSuccess("")} />

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <ProgressBar
          value={data?.overall_completion_pct ?? 0}
          label="Overall Course Completion (Target Role)"
        />
        <p className="text-muted" style={{ marginTop: "0.6rem", marginBottom: 0 }}>
          Completing a course requires a recorded assessment score of at least <strong>60</strong>.
          Once completed, mapped skills are automatically added to your profile.
        </p>
      </div>

      <div className="card" style={{ marginBottom: "1.25rem" }}>
        <h2 className="card-title">Start Tracking a Course</h2>
        <form onSubmit={handleTrackById} className="inline-form">
          <input
            type="number"
            min="1"
            className="form-control"
            placeholder="Course ID (e.g., 1)"
            value={newCourseId}
            onChange={(e) => setNewCourseId(e.target.value)}
            required
          />
          <button type="submit" className="btn btn-primary btn-sm" disabled={busyCourseId !== null}>
            Start Course
          </button>
        </form>
      </div>

      {!data?.items?.length ? (
        <EmptyState
          title="No tracked courses yet"
          description="Pick a course from Recommendations or enter a course ID above to begin tracking your progress."
          action={
            <Link to="/recommendations" className="btn btn-primary">
              Go to Recommendations
            </Link>
          }
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {data.items.map((item) => {
            const draft = drafts[item.course_id] || {
              status: item.status,
              progress_pct: String(item.progress_pct),
              score: item.assessment_score ?? "",
            };
            const isBusy = busyCourseId === item.course_id;
            return (
              <div key={item.progress_id} className="card" style={{ marginTop: 0 }}>
                <div className="flex-between" style={{ marginBottom: "0.65rem" }}>
                  <div>
                    <h3 style={{ margin: 0 }}>{item.title}</h3>
                    <span className="text-muted">
                      Course #{item.course_id}
                      {item.completed_at
                        ? ` • Completed ${new Date(item.completed_at).toLocaleDateString()}`
                        : ""}
                    </span>
                  </div>
                  <StatusBadge label={item.status} />
                </div>

                <ProgressBar value={item.progress_pct} label="Individual Progress" />

                <div className="grid grid-2" style={{ marginTop: "1rem" }}>
                  <div className="inline-form">
                    <select
                      className="form-control"
                      value={draft.status}
                      onChange={(e) => {
                        const nextStatus = e.target.value;
                        setDraftField(item.course_id, "status", nextStatus);
                        if (nextStatus === "Not Started") {
                          setDraftField(item.course_id, "progress_pct", "0");
                        } else if (nextStatus === "Completed") {
                          setDraftField(item.course_id, "progress_pct", "100");
                        } else if (draft.progress_pct === "0" || draft.progress_pct === "100") {
                          setDraftField(item.course_id, "progress_pct", "50");
                        }
                      }}
                      aria-label={`Status for ${item.title}`}
                    >
                      {STATUS_OPTIONS.map((status) => (
                        <option key={status} value={status}>
                          {status}
                        </option>
                      ))}
                    </select>

                    <input
                      type="number"
                      min="1"
                      max="99"
                      className="form-control"
                      style={{ width: "110px", minWidth: "110px" }}
                      value={draft.progress_pct}
                      disabled={draft.status !== "In Progress"}
                      onChange={(e) => setDraftField(item.course_id, "progress_pct", e.target.value)}
                      aria-label={`Progress percentage for ${item.title}`}
                    />

                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={isBusy}
                      onClick={() => handleSaveProgress(item.course_id)}
                    >
                      Save Status
                    </button>
                  </div>

                  <div className="inline-form">
                    <input
                      type="number"
                      min="0"
                      max="100"
                      className="form-control"
                      style={{ width: "140px", minWidth: "140px" }}
                      placeholder="Score (0-100)"
                      value={draft.score}
                      onChange={(e) => setDraftField(item.course_id, "score", e.target.value)}
                      aria-label={`Assessment score for ${item.title}`}
                    />
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      disabled={isBusy}
                      onClick={() => handleSaveScore(item.course_id)}
                    >
                      Save Score
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
