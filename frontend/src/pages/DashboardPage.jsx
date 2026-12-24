import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractErrorCode, extractErrorMessage } from "../api/client";
import { getLearnerProfile } from "../api/learnerApi";
import { getProgress } from "../api/progressApi";
import { getSkillGap } from "../api/skillGapApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function DashboardPage() {
  const { learner } = useAuth();
  const [profile, setProfile] = useState(null);
  const [skillGap, setSkillGap] = useState(null);
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [progressNotice, setProgressNotice] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      setProgressNotice("");
      try {
        const profileData = await getLearnerProfile(learner.learner_id);
        if (!active) return;
        setProfile(profileData);

        if (profileData.target_role_id) {
          try {
            const gapData = await getSkillGap(learner.learner_id);
            if (active) setSkillGap(gapData);
          } catch (gapErr) {
            if (extractErrorCode(gapErr) !== "TARGET_ROLE_NOT_SET" && active) {
              setError(extractErrorMessage(gapErr));
            }
          }
        } else if (active) {
          setSkillGap(null);
        }

        try {
          const progressData = await getProgress(learner.learner_id);
          if (active) setProgress(progressData);
        } catch (progErr) {
          if (active) {
            setProgressNotice(
              progErr?.response?.status === 404
                ? "Progress Tracking API is not yet mounted in app/main.py."
                : extractErrorMessage(progErr)
            );
          }
        }
      } catch (err) {
        if (active) setError(extractErrorMessage(err, "Failed to load dashboard."));
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [learner.learner_id]);

  if (loading) {
    return <LoadingSpinner message="Loading your dashboard..." />;
  }

  const coveragePct = skillGap?.skill_coverage_pct ?? 0;
  const completionPct = progress?.overall_completion_pct ?? 0;
  const completedCount = (progress?.items || []).filter((item) => item.status === "Completed").length;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Welcome back, {profile?.full_name || learner.full_name}</h1>
          <p className="page-subtitle">
            {profile?.target_role_name
              ? `Target Role: ${profile.target_role_name}`
              : "Select a target role in your profile to unlock personalized skill gap analysis."}
          </p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <Link to="/profile" className="btn btn-secondary">
            Manage Profile
          </Link>
          <Link to="/report" className="btn btn-primary">
            View Report
          </Link>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />
      {progressNotice && <ErrorBanner message={progressNotice} variant="info" />}

      <div className="grid grid-4">
        <div className="stat-card">
          <div className="stat-label">Target Role</div>
          <div className="stat-value" style={{ fontSize: "1.2rem" }}>
            {profile?.target_role_name || "Not Set"}
          </div>
          <div className="stat-hint">Single active career goal</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Skill Coverage</div>
          <div className="stat-value">{coveragePct.toFixed(2)}%</div>
          <div className="stat-hint">
            {skillGap
              ? `${skillGap.matched_count} of ${skillGap.total_required_count} required skills`
              : "Select a role to calculate"}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Overall Completion</div>
          <div className="stat-value">{completionPct.toFixed(2)}%</div>
          <div className="stat-hint">{completedCount} course(s) completed</div>
        </div>

        <div className="stat-card">
          <div className="stat-label">Current Skills</div>
          <div className="stat-value">{profile?.current_skills?.length || 0}</div>
          <div className="stat-hint">
            {skillGap ? `${skillGap.missing_count} missing for role` : "Canonical skills"}
          </div>
        </div>
      </div>

      <div className="grid grid-2 section-spacing">
        <div className="card">
          <div className="flex-between" style={{ marginBottom: "0.75rem" }}>
            <h2 className="card-title" style={{ margin: 0 }}>
              Readiness Overview
            </h2>
            <Link to="/skill-gap" className="btn btn-secondary btn-sm">
              Analyze Gaps
            </Link>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
            <ProgressBar value={coveragePct} label="Skill Coverage Percentage" />
            <ProgressBar value={completionPct} label="Overall Course Completion" />
          </div>

          {skillGap?.missing_skills?.length > 0 && (
            <div style={{ marginTop: "1.25rem" }}>
              <div className="form-label">Priority Missing Skills</div>
              <div className="skill-tags">
                {skillGap.missing_skills.map((skill) => (
                  <SkillTag key={skill.skill_id} name={skill.skill_name} variant="missing" />
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="card">
          <div className="flex-between" style={{ marginBottom: "0.75rem" }}>
            <h2 className="card-title" style={{ margin: 0 }}>
              Tracked Courses
            </h2>
            <Link to="/progress" className="btn btn-secondary btn-sm">
              Update Progress
            </Link>
          </div>

          {!progress?.items?.length ? (
            <EmptyState
              title="No tracked courses yet"
              description="Start a recommended course to track your status, progress percentage, and assessment score."
              action={
                <Link to="/recommendations" className="btn btn-primary btn-sm">
                  Browse Recommendations
                </Link>
              }
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              {progress.items.slice(0, 4).map((item) => (
                <div
                  key={item.progress_id}
                  style={{
                    padding: "0.75rem",
                    border: "1px solid var(--border)",
                    borderRadius: "var(--radius-md)",
                  }}
                >
                  <div className="flex-between" style={{ marginBottom: "0.4rem" }}>
                    <strong>{item.title}</strong>
                    <StatusBadge label={item.status} />
                  </div>
                  <ProgressBar value={item.progress_pct} label="Course Progress" />
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
