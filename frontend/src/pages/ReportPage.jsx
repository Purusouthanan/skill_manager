import { useEffect, useState } from "react";
import { extractErrorMessage } from "../api/client";
import { getLearnerReport } from "../api/reportApi";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import ProgressBar from "../components/ProgressBar";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

export default function ReportPage() {
  const { learner } = useAuth();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await getLearnerReport(learner.learner_id);
        if (active) setReport(data);
      } catch (err) {
        if (active) {
          setError(
            err?.response?.status === 404
              ? "Reports API (/api/v1/learners/{id}/report) is not yet mounted in app/main.py."
              : extractErrorMessage(err, "Unable to generate learner report.")
          );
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
    return <LoadingSpinner message="Generating consolidated report..." />;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Consolidated Learning Report</h1>
          <p className="page-subtitle">
            {report
              ? `Generated on ${new Date(report.generated_at).toLocaleString()}`
              : "Read-only summary of skills, gaps, recommendations, and course progress."}
          </p>
        </div>
        {report && (
          <button
            type="button"
            className="btn btn-primary no-print"
            onClick={() => window.print()}
          >
            Print / Save as PDF
          </button>
        )}
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />

      {report && (
        <>
          <div className="card">
            <h2 className="card-title">Learner Summary</h2>
            <div className="grid grid-3">
              <div>
                <div className="stat-label">Learner</div>
                <strong>{report.learner.full_name}</strong>
                <div className="text-muted">{report.learner.email}</div>
              </div>
              <div>
                <div className="stat-label">Target Role</div>
                <strong>{report.target_role?.role_name || "Not Selected"}</strong>
                {report.learner.education_level && (
                  <div className="text-muted">{report.learner.education_level}</div>
                )}
              </div>
              <div>
                <div className="stat-label">Key Metrics</div>
                <div>
                  Skill Coverage: <strong>{report.skill_summary.skill_coverage_pct.toFixed(2)}%</strong>
                </div>
                <div>
                  Course Completion:{" "}
                  <strong>{report.learning_progress.overall_completion_pct.toFixed(2)}%</strong>
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <h2 className="card-title">Skill Breakdown</h2>
            <div style={{ marginBottom: "1rem" }}>
              <ProgressBar
                value={report.skill_summary.skill_coverage_pct}
                label={`Skill Coverage (${report.skill_summary.matched_count}/${report.skill_summary.total_required_count} required)`}
              />
            </div>

            <div className="grid grid-3">
              <div>
                <div className="form-label">Matched Skills</div>
                <div className="skill-tags">
                  {report.skill_summary.matched_skills.length ? (
                    report.skill_summary.matched_skills.map((s) => (
                      <SkillTag key={s.skill_id} name={s.skill_name} variant="matched" />
                    ))
                  ) : (
                    <span className="text-muted">None</span>
                  )}
                </div>
              </div>

              <div>
                <div className="form-label">Missing Skills</div>
                <div className="skill-tags">
                  {report.skill_summary.missing_skills.length ? (
                    report.skill_summary.missing_skills.map((s) => (
                      <SkillTag key={s.skill_id} name={s.skill_name} variant="missing" />
                    ))
                  ) : (
                    <span className="text-muted">None</span>
                  )}
                </div>
              </div>

              <div>
                <div className="form-label">Extra Skills</div>
                <div className="skill-tags">
                  {report.skill_summary.extra_skills.length ? (
                    report.skill_summary.extra_skills.map((s) => (
                      <SkillTag key={s.skill_id} name={s.skill_name} variant="extra" />
                    ))
                  ) : (
                    <span className="text-muted">None</span>
                  )}
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <h2 className="card-title">
              Recommended Courses ({report.recommended_courses.length})
            </h2>
            {report.recommended_courses.length ? (
              <div className="table-wrapper">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Course</th>
                      <th>Difficulty</th>
                      <th>Duration</th>
                      <th>Mapped Missing Skills</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.recommended_courses.map((course) => (
                      <tr key={course.course_id}>
                        <td>
                          <strong>{course.title}</strong>
                          <div className="text-muted">{course.description}</div>
                        </td>
                        <td>
                          <StatusBadge label={course.difficulty_level} />
                        </td>
                        <td>{course.estimated_hours} hrs</td>
                        <td>
                          <div className="skill-tags">
                            {course.matched_missing_skills.map((s) => (
                              <SkillTag key={s.skill_id} name={s.skill_name} variant="missing" />
                            ))}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-muted" style={{ marginBottom: 0 }}>
                No recommended courses at this time.
              </p>
            )}
          </div>

          <div className="card">
            <div className="flex-between" style={{ marginBottom: "0.75rem" }}>
              <h2 className="card-title" style={{ margin: 0 }}>
                Learning Progress ({report.learning_progress.tracked_courses.length})
              </h2>
              <span className="text-muted">
                Overall Completion:{" "}
                <strong>{report.learning_progress.overall_completion_pct.toFixed(2)}%</strong>
              </span>
            </div>

            {report.learning_progress.tracked_courses.length ? (
              <div className="table-wrapper">
                <table className="table">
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
                    {report.learning_progress.tracked_courses.map((item) => (
                      <tr key={item.progress_id}>
                        <td>
                          <strong>{item.title}</strong>
                        </td>
                        <td>
                          <StatusBadge label={item.status} />
                        </td>
                        <td>{item.progress_pct}%</td>
                        <td>{item.assessment_score ?? "—"}</td>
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
              <p className="text-muted" style={{ marginBottom: 0 }}>
                No courses tracked yet.
              </p>
            )}
          </div>
        </>
      )}
    </div>
  );
}
