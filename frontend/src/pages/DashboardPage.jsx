import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchLearnerReport } from "../api/reportApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function DashboardPage() {
  const { user } = useAuth();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadDashboard = useCallback(async () => {
    if (!user?.learner_id) return;
    setLoading(true);
    setError(null);
    try {
      const data = await fetchLearnerReport(user.learner_id);
      setReport(data);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [user?.learner_id]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  if (loading) {
    return <LoadingSpinner label="Loading your learning dashboard..." />;
  }

  const skillSummary = report?.skill_summary;
  const progress = report?.learning_progress;
  const targetRole = report?.target_role;

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Welcome, {report?.learner?.full_name || user?.full_name}</h1>
          <p className="page-subtitle">
            {targetRole
              ? `Active Target Role: ${targetRole.role_name}`
              : "Select a target career role in your Profile to unlock skill gap analysis."}
          </p>
        </div>
        <div className="page-actions">
          <Link to="/profile" className="btn btn-secondary">
            Manage Profile
          </Link>
          <Link to="/report" className="btn btn-primary">
            View Full Report
          </Link>
        </div>
      </div>

      <ErrorBanner error={error} onRetry={loadDashboard} />

      {report && (
        <>
          <div className="kpi-grid">
            <div className="card kpi-card">
              <span className="kpi-label">Skill Coverage</span>
              <strong className="kpi-value">
                {Number(skillSummary?.skill_coverage_pct || 0).toFixed(2)}%
              </strong>
              <ProgressBar
                value={skillSummary?.skill_coverage_pct || 0}
                showPercent={false}
              />
            </div>

            <div className="card kpi-card">
              <span className="kpi-label">Overall Course Completion</span>
              <strong className="kpi-value">
                {Number(progress?.overall_completion_pct || 0).toFixed(2)}%
              </strong>
              <ProgressBar
                value={progress?.overall_completion_pct || 0}
                showPercent={false}
              />
            </div>

            <div className="card kpi-card">
              <span className="kpi-label">Matched / Missing Skills</span>
              <strong className="kpi-value">
                {skillSummary?.matched_count || 0} / {skillSummary?.missing_count || 0}
              </strong>
              <span className="kpi-meta">
                of {skillSummary?.total_required_count || 0} required skills
              </span>
            </div>

            <div className="card kpi-card">
              <span className="kpi-label">Recommended Courses</span>
              <strong className="kpi-value">
                {report.recommended_courses?.length || 0}
              </strong>
              <span className="kpi-meta">
                {progress?.completed_count || 0} tracked course(s) completed
              </span>
            </div>
          </div>

          {!targetRole ? (
            <EmptyState
              title="No Target Career Role Selected"
              message="Choose your target role and add your current skills in Learner Profile to generate personalized gap analysis and course recommendations."
              actionLabel="Set Up Learner Profile"
              actionTo="/profile"
            />
          ) : (
            <div className="two-col-grid">
              <section className="card">
                <div className="card-header">
                  <h2>Skill Snapshot</h2>
                  <Link to="/skill-gap" className="text-link">
                    Open Skill Gap
                  </Link>
                </div>
                <div className="tag-section">
                  <h3>Missing Skills ({skillSummary?.missing_skills?.length || 0})</h3>
                  {skillSummary?.missing_skills?.length ? (
                    <div className="tag-list">
                      {skillSummary.missing_skills.map((skill) => (
                        <SkillTag
                          key={skill.skill_id}
                          name={skill.skill_name}
                          variant="missing"
                        />
                      ))}
                    </div>
                  ) : (
                    <p className="muted">All required skills are matched.</p>
                  )}
                </div>
                <div className="tag-section">
                  <h3>Matched Skills ({skillSummary?.matched_skills?.length || 0})</h3>
                  {skillSummary?.matched_skills?.length ? (
                    <div className="tag-list">
                      {skillSummary.matched_skills.map((skill) => (
                        <SkillTag
                          key={skill.skill_id}
                          name={skill.skill_name}
                          variant="matched"
                        />
                      ))}
                    </div>
                  ) : (
                    <p className="muted">No required skills matched yet.</p>
                  )}
                </div>
              </section>

              <section className="card">
                <div className="card-header">
                  <h2>Recent Course Progress</h2>
                  <Link to="/progress" className="text-link">
                    Track Progress
                  </Link>
                </div>
                {progress?.tracked_courses?.length ? (
                  <ul className="compact-list">
                    {progress.tracked_courses.slice(0, 5).map((item) => (
                      <li key={item.progress_id} className="compact-list-item">
                        <div>
                          <strong>{item.title}</strong>
                          <span className="muted block">
                            Progress: {item.progress_pct}%
                            {item.assessment_score !== null &&
                            item.assessment_score !== undefined
                              ? ` · Score: ${item.assessment_score}/100`
                              : " · No assessment yet"}
                          </span>
                        </div>
                        <StatusBadge label={item.status} />
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted">
                    No courses are being tracked yet. Visit Recommendations to start a course.
                  </p>
                )}
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
