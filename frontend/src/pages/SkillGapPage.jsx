import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { extractErrorCode, extractErrorMessage } from "../api/client";
import { getSkillGap } from "../api/skillGapApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import { useAuth } from "../context/AuthContext";

export default function SkillGapPage() {
  const { learner } = useAuth();
  const [gap, setGap] = useState(null);
  const [needsRole, setNeedsRole] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      setNeedsRole(false);
      try {
        const data = await getSkillGap(learner.learner_id);
        if (active) setGap(data);
      } catch (err) {
        if (!active) return;
        if (extractErrorCode(err) === "TARGET_ROLE_NOT_SET") {
          setNeedsRole(true);
        } else {
          setError(extractErrorMessage(err, "Unable to compute skill gap analysis."));
        }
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
    return <LoadingSpinner message="Analyzing your skill gap..." />;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Skill Gap Analysis</h1>
          <p className="page-subtitle">
            {gap
              ? `Comparing your current skills against ${gap.role_name}`
              : "See how your current skills compare to your target career role."}
          </p>
        </div>
        {gap && (
          <Link to="/recommendations" className="btn btn-primary">
            View Recommended Courses
          </Link>
        )}
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      {needsRole ? (
        <EmptyState
          title="Select a target role first"
          description="You need an active target career role before running Skill Gap Analysis."
          action={
            <Link to="/profile" className="btn btn-primary">
              Go to Learner Profile
            </Link>
          }
        />
      ) : gap ? (
        <>
          <div className="grid grid-4">
            <div className="stat-card">
              <div className="stat-label">Target Role</div>
              <div className="stat-value" style={{ fontSize: "1.2rem" }}>
                {gap.role_name}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Total Required</div>
              <div className="stat-value">{gap.total_required_count}</div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Matched</div>
              <div className="stat-value" style={{ color: "var(--success)" }}>
                {gap.matched_count}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Missing</div>
              <div className="stat-value" style={{ color: "var(--danger)" }}>
                {gap.missing_count}
              </div>
            </div>
          </div>

          <div className="card section-spacing">
            <ProgressBar
              value={gap.skill_coverage_pct}
              label={`Skill Coverage Percentage (${gap.matched_count}/${gap.total_required_count})`}
            />
            {gap.total_required_count > 0 && gap.missing_count === 0 && (
              <p style={{ marginTop: "0.85rem", marginBottom: 0, color: "var(--success)", fontWeight: 600 }}>
                All required skills matched! You have 100.00% coverage for {gap.role_name}.
              </p>
            )}
          </div>

          <div className="grid grid-3 section-spacing">
            <div className="card">
              <h2 className="card-title">Matched Skills ({gap.matched_skills.length})</h2>
              {gap.matched_skills.length ? (
                <div className="skill-tags">
                  {gap.matched_skills.map((skill) => (
                    <SkillTag key={skill.skill_id} name={skill.skill_name} variant="matched" />
                  ))}
                </div>
              ) : (
                <p className="text-muted">No matched skills yet.</p>
              )}
            </div>

            <div className="card">
              <h2 className="card-title">Missing Skills ({gap.missing_skills.length})</h2>
              {gap.missing_skills.length ? (
                <div className="skill-tags">
                  {gap.missing_skills.map((skill) => (
                    <SkillTag key={skill.skill_id} name={skill.skill_name} variant="missing" />
                  ))}
                </div>
              ) : (
                <p className="text-muted">No missing skills — great job!</p>
              )}
            </div>

            <div className="card">
              <h2 className="card-title">Extra Skills ({gap.extra_skills.length})</h2>
              {gap.extra_skills.length ? (
                <div className="skill-tags">
                  {gap.extra_skills.map((skill) => (
                    <SkillTag key={skill.skill_id} name={skill.skill_name} variant="extra" />
                  ))}
                </div>
              ) : (
                <p className="text-muted">No extra skills outside this role.</p>
              )}
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
}
