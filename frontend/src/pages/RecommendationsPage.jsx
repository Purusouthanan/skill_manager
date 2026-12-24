import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { updateCourseProgress } from "../api/progressApi";
import { fetchRecommendations } from "../api/recommendationApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"];

export default function RecommendationsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const learnerId = user?.learner_id;

  const [data, setData] = useState(null);
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [availableSkills, setAvailableSkills] = useState([]);
  const [needsRole, setNeedsRole] = useState(false);
  const [loading, setLoading] = useState(true);
  const [startingId, setStartingId] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const loadRecommendations = useCallback(async () => {
    if (!learnerId) return;
    setLoading(true);
    setError(null);
    setNeedsRole(false);
    try {
      const response = await fetchRecommendations(learnerId, {
        difficulty_level: difficultyFilter || undefined,
        skill_id: skillFilter || undefined,
      });
      setData(response);

      if (!difficultyFilter && !skillFilter) {
        const skillMap = new Map();
        (response?.recommended_courses || []).forEach((course) => {
          (course.matched_missing_skills || []).forEach((skill) => {
            skillMap.set(skill.skill_id, skill);
          });
        });
        setAvailableSkills(Array.from(skillMap.values()));
      }
    } catch (err) {
      if (err?.code === "TARGET_ROLE_NOT_SET") {
        setNeedsRole(true);
        setData(null);
      } else {
        setError(err);
      }
    } finally {
      setLoading(false);
    }
  }, [learnerId, difficultyFilter, skillFilter]);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const handleStartCourse = async (courseId) => {
    setStartingId(courseId);
    setError(null);
    try {
      await updateCourseProgress(learnerId, courseId, {
        status: "In Progress",
        progress_pct: 50,
      });
      setNotice("Course added to Progress Tracking as In Progress (50%).");
    } catch (err) {
      setError(err);
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Learning Recommendations</h1>
          <p className="page-subtitle">
            {data
              ? `Uncompleted courses mapped to your missing skills for ${data.role_name}.`
              : "Curated rule-based courses to close your skill gaps."}
          </p>
        </div>
        <div className="page-actions">
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => navigate("/progress")}
          >
            Go to Progress Tracking
          </button>
        </div>
      </div>

      <ErrorBanner error={error} onRetry={loadRecommendations} />
      {notice && (
        <div className="alert alert-success" role="status">
          <div className="alert-body">{notice}</div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setNotice("")}>
            Dismiss
          </button>
        </div>
      )}

      {needsRole ? (
        <EmptyState
          title="No Target Career Role Selected"
          message="Choose your target career role in Learner Profile to receive targeted course recommendations."
          actionLabel="Go to Learner Profile"
          actionTo="/profile"
        />
      ) : (
        <>
          <div className="card filter-bar">
            <div className="form-group">
              <label htmlFor="filter-difficulty">Difficulty Level</label>
              <select
                id="filter-difficulty"
                value={difficultyFilter}
                onChange={(e) => setDifficultyFilter(e.target.value)}
              >
                <option value="">All Levels</option>
                {DIFFICULTIES.map((level) => (
                  <option key={level} value={level}>
                    {level}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="filter-skill">Missing Skill</label>
              <select
                id="filter-skill"
                value={skillFilter}
                onChange={(e) => setSkillFilter(e.target.value)}
              >
                <option value="">All Missing Skills</option>
                {availableSkills.map((skill) => (
                  <option key={skill.skill_id} value={skill.skill_id}>
                    {skill.skill_name}
                  </option>
                ))}
              </select>
            </div>

            {(difficultyFilter || skillFilter) && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setDifficultyFilter("");
                  setSkillFilter("");
                }}
              >
                Clear Filters
              </button>
            )}
          </div>

          {loading ? (
            <LoadingSpinner label="Fetching recommended courses..." />
          ) : data?.recommended_courses?.length ? (
            <div className="card-grid">
              {data.recommended_courses.map((course) => (
                <article key={course.course_id} className="card course-card">
                  <div className="course-card-top">
                    <StatusBadge label={course.difficulty_level} />
                    <span className="muted">
                      {Number(course.estimated_hours).toFixed(1)} hrs
                    </span>
                  </div>
                  <h3>{course.title}</h3>
                  <p className="course-desc">{course.description}</p>
                  <div className="tag-list">
                    {(course.matched_missing_skills || []).map((skill) => (
                      <SkillTag
                        key={skill.skill_id}
                        name={skill.skill_name}
                        variant="missing"
                      />
                    ))}
                  </div>
                  <div className="course-card-actions">
                    <button
                      type="button"
                      className="btn btn-primary btn-block"
                      disabled={startingId === course.course_id}
                      onClick={() => handleStartCourse(course.course_id)}
                    >
                      {startingId === course.course_id
                        ? "Starting..."
                        : "Start / Track Course"}
                    </button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <EmptyState
              title="No Additional Courses Required"
              message={
                data?.missing_skill_count === 0
                  ? "You have matched all required skills for your target role! No further courses are currently needed."
                  : "No recommended courses match your selected filters."
              }
              actionLabel={
                data?.missing_skill_count === 0 ? "View Consolidated Report" : undefined
              }
              actionTo={data?.missing_skill_count === 0 ? "/report" : undefined}
            />
          )}
        </>
      )}
    </div>
  );
}
