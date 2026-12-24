import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchSkillGap } from "../api/skillGapApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import { useAuth } from "../context/AuthContext";

export default function SkillGapPage() {
  const { user } = useAuth();
  const [gap, setGap] = useState(null);
  const [needsRole, setNeedsRole] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadGap = useCallback(async () => {
    if (!user?.learner_id) return;
    setLoading(true);
    setError(null);
    setNeedsRole(false);
    try {
      const data = await fetchSkillGap(user.learner_id);
      setGap(data);
    } catch (err) {
      if (err?.code === "TARGET_ROLE_NOT_SET") {
        setNeedsRole(true);
        setGap(null);
      } else {
        setError(err);
      }
    } finally {
      setLoading(false);
    }
  }, [user?.learner_id]);

  useEffect(() => {
    loadGap();
  }, [loadGap]);

  if (loading) {
    return <LoadingSpinner label="Analyzing skill gaps..." />;
  }

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Skill Gap Analysis</h1>
          <p className="page-subtitle">
            {gap
              ? `Deterministic comparison against ${gap.role_name} requirements.`
              : "Compare your current skills with your target career role."}
          </p>
        </div>
        <div className="page-actions">
          <button type="button" className="btn btn-secondary" onClick={loadGap}>
            Refresh Analysis
          </button>
          <Link to="/recommendations" className="btn btn-primary">
            View Recommendations
          </Link>
        </div>
      </div>

      <ErrorBanner error={error} onRetry={loadGap} />

      {needsRole ? (
        <EmptyState
          title="No Target Career Role Selected"
          message="Select an active target career role in your Learner Profile to calculate matched skills, missing skills, and Skill Coverage Percentage."
          actionLabel="Go to Learner Profile"
          actionTo="/profile"
        />
      ) : (
        gap && (
          <>
            <section className="card">
              <div className="kpi-grid">
                <div>
                  <span className="kpi-label">Target Role</span>
                  <strong className="kpi-value-sm">{gap.role_name}</strong>
                </div>
                <div>
                  <span className="kpi-label">Total Required</span>
                  <strong className="kpi-value-sm">{gap.total_required_count}</strong>
                </div>
                <div>
                  <span className="kpi-label">Matched</span>
                  <strong className="kpi-value-sm text-success">
                    {gap.matched_count}
                  </strong>
                </div>
                <div>
                  <span className="kpi-label">Missing</span>
                  <strong className="kpi-value-sm text-danger">
                    {gap.missing_count}
                  </strong>
                </div>
              </div>
              <div className="spacer-top">
                <ProgressBar
                  value={gap.skill_coverage_pct}
                  label="Skill Coverage Percentage (BR-04)"
                />
              </div>
              {gap.missing_count === 0 && (
                <div className="alert alert-success spacer-top" role="status">
                  All required skills matched! You have 100.00% skill coverage for{" "}
                  <strong>{gap.role_name}</strong>.
                </div>
              )}
            </section>

            <div className="two-col-grid">
              <section className="card">
                <h2>Matched Skills ({gap.matched_skills?.length || 0})</h2>
                {gap.matched_skills?.length ? (
                  <div className="tag-list">
                    {gap.matched_skills.map((skill) => (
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
              </section>

              <section className="card">
                <h2>Missing Skills ({gap.missing_skills?.length || 0})</h2>
                {gap.missing_skills?.length ? (
                  <div className="tag-list">
                    {gap.missing_skills.map((skill) => (
                      <SkillTag
                        key={skill.skill_id}
                        name={skill.skill_name}
                        variant="missing"
                      />
                    ))}
                  </div>
                ) : (
                  <p className="muted">No missing skills — you meet every role requirement.</p>
                )}
              </section>
            </div>

            {gap.extra_skills?.length > 0 && (
              <section className="card">
                <h2>Extra Skills ({gap.extra_skills.length})</h2>
                <p className="muted">
                  These skills are in your profile but not required for {gap.role_name}.
                  They are excluded from the coverage percentage formula (BR-04).
                </p>
                <div className="tag-list">
                  {gap.extra_skills.map((skill) => (
                    <SkillTag
                      key={skill.skill_id}
                      name={skill.skill_name}
                      variant="extra"
                    />
                  ))}
                </div>
              </section>
            )}
          </>
        )
      )}
    </div>
  );
}
