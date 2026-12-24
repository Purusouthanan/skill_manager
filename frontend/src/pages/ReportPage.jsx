import { useCallback, useEffect, useState } from "react";
import { fetchLearnerReport } from "../api/reportApi";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function ReportPage() {
  const { user } = useAuth();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadReport = useCallback(async () => {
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
    loadReport();
  }, [loadReport]);

  if (loading) {
    return <LoadingSpinner label="Generating consolidated report..." />;
  }

  const skillSummary = report?.skill_summary;
  const progress = report?.learning_progress;

  return (
    <div className="page report-page">
      <div className="page-header">
        <div>
          <h1>Consolidated Learner Report</h1>
          <p className="page-subtitle">
            Read-only readiness summary derived directly from live Modules 1–4 data.
          </p>
        </div>
        <div className="page-actions no-print">
          <button type="button" className="btn btn-secondary" onClick={loadReport}>
            Refresh Report
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => window.print()}
          >
            Print / Save as PDF
          </button>
        </div>
      </div>

      <ErrorBanner error={error} onRetry={loadReport} />

      {report && (
        <div className="report-sheet">
          <section className="card report-meta-card">
            <div className="meta-grid">
              <div>
                <span className="kpi-label">Learner Name</span>
                <strong>{report.learner.full_name}</strong>
                <span className="muted block">{report.learner.email}</span>
              </div>
              <div>
                <span className="kpi-label">Active Target Role</span>
                <strong>{report.target_role?.role_name || "Not Selected"}</strong>
              </div>
              <div>
                <span className="kpi-label">Report Generated At</span>
                <strong>
                  {new Date(report.generated_at).toLocaleString()}
                </strong>
              </div>
            </div>
          </section>

          <section className="card">
            <h2>Skill Coverage &amp; Gap Summary</h2>
            <ProgressBar
              value={skillSummary?.skill_coverage_pct || 0}
              label={`Skill Coverage (${skillSummary?.matched_count || 0} / ${skillSummary?.total_required_count || 0} required skills)`}
            />

            <div className="two-col-grid spacer-top">
              <div>
                <h3>Current Skills ({skillSummary?.current_skills?.length || 0})</h3>
                <div className="tag-list">
                  {skillSummary?.current_skills?.length ? (
                    skillSummary.current_skills.map((skill) => (
                      <SkillTag
                        key={skill.skill_id}
                        name={skill.skill_name}
                        variant="neutral"
                        source={skill.acquired_source}
                      />
                    ))
                  ) : (
                    <span className="muted">None recorded</span>
                  )}
                </div>
              </div>
              <div>
                <h3>Missing Skills ({skillSummary?.missing_skills?.length || 0})</h3>
                <div className="tag-list">
                  {skillSummary?.missing_skills?.length ? (
                    skillSummary.missing_skills.map((skill) => (
                      <SkillTag
                        key={skill.skill_id}
                        name={skill.skill_name}
                        variant="missing"
                      />
                    ))
                  ) : (
                    <span className="muted">None — all required skills matched</span>
                  )}
                </div>
              </div>
            </div>

            {skillSummary?.extra_skills?.length > 0 && (
              <div className="spacer-top">
                <h3>Extra Skills ({skillSummary.extra_skills.length})</h3>
                <div className="tag-list">
                  {skillSummary.extra_skills.map((skill) => (
                    <SkillTag
                      key={skill.skill_id}
                      name={skill.skill_name}
                      variant="extra"
                    />
                  ))}
                </div>
              </div>
            )}
          </section>

          <section className="card">
            <h2>Recommended Courses ({report.recommended_courses?.length || 0})</h2>
            {report.recommended_courses?.length ? (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Course Title</th>
                      <th>Mapped Missing Skill(s)</th>
                      <th>Difficulty</th>
                      <th>Duration</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.recommended_courses.map((course) => (
                      <tr key={course.course_id}>
                        <td>
                          <strong>{course.title}</strong>
                          <span className="muted block">{course.description}</span>
                        </td>
                        <td>
                          {(course.matched_missing_skills || [])
                            .map((s) => s.skill_name)
                            .join(", ")}
                        </td>
                        <td>
                          <StatusBadge label={course.difficulty_level} />
                        </td>
                        <td>{Number(course.estimated_hours).toFixed(1)} hrs</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="muted">No additional courses are currently recommended.</p>
            )}
          </section>

          <section className="card">
            <h2>Learning Progress &amp; Assessments</h2>
            <ProgressBar
              value={progress?.overall_completion_pct || 0}
              label={`Overall Course Completion (${progress?.completed_count || 0} completed / ${progress?.total_tracked_count || 0} tracked)`}
            />

            {progress?.tracked_courses?.length ? (
              <div className="table-wrap spacer-top">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Course</th>
                      <th>Status</th>
                      <th>Progress</th>
                      <th>Assessment Score</th>
                      <th>Completed Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {progress.tracked_courses.map((item) => (
                      <tr key={item.progress_id}>
                        <td>
                          <strong>{item.title}</strong>
                        </td>
                        <td>
                          <StatusBadge label={item.status} />
                        </td>
                        <td>{item.progress_pct}%</td>
                        <td>
                          {item.assessment_score !== null &&
                          item.assessment_score !== undefined
                            ? `${item.assessment_score} / 100`
                            : "—"}
                        </td>
                        <td>
                          {item.completed_at
                            ? new Date(item.completed_at).toLocaleDateString()
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="muted spacer-top">No tracked courses recorded yet.</p>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
