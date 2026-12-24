import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { extractErrorCode, extractErrorMessage } from "../api/client";
import { updateCourseProgress } from "../api/progressApi";
import { getRecommendations } from "../api/recommendationApi";
import { getSkillGap } from "../api/skillGapApi";
import EmptyState from "../components/EmptyState";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import SkillTag from "../components/SkillTag";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";

const DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"];

export default function RecommendationsPage() {
  const { learner } = useAuth();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [missingSkills, setMissingSkills] = useState([]);
  const [difficultyFilter, setDifficultyFilter] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [startingId, setStartingId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setError("");
    setNotice("");
    try {
      const gap = await getSkillGap(learner.learner_id);
      setMissingSkills(gap.missing_skills || []);

      const result = await getRecommendations(learner.learner_id, {
        difficulty_level: difficultyFilter || undefined,
        skill_id: skillFilter || undefined,
      });
      setData(result);
    } catch (err) {
      const code = extractErrorCode(err);
      if (code === "TARGET_ROLE_NOT_SET") {
        setNotice("Select a target career role in your profile to receive course recommendations.");
        setData(null);
      } else if (err?.response?.status === 404) {
        setNotice(
          "Learning Recommendations API (/api/v1/learners/{id}/recommendations) is not yet mounted in app/main.py."
        );
        setData(null);
      } else {
        setError(extractErrorMessage(err, "Unable to load recommendations."));
      }
    } finally {
      setLoading(false);
    }
  }, [learner.learner_id, difficultyFilter, skillFilter]);

  useEffect(() => {
    loadRecommendations();
  }, [loadRecommendations]);

  const handleStartCourse = async (courseId) => {
    setError("");
    setStartingId(courseId);
    try {
      await updateCourseProgress(learner.learner_id, courseId, {
        status: "In Progress",
      });
      navigate("/progress");
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to start tracking this course."));
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Learning Recommendations</h1>
          <p className="page-subtitle">
            {data
              ? `Targeted, uncompleted courses for ${data.role_name} (${data.missing_skill_count} missing skill(s)).`
              : "Discover courses tailored strictly to your missing skills."}
          </p>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />
      {notice && <ErrorBanner message={notice} variant="info" />}

      {missingSkills.length > 0 && (
        <div className="card" style={{ marginBottom: "1.25rem" }}>
          <div className="inline-form">
            <select
              className="form-control"
              value={difficultyFilter}
              onChange={(e) => setDifficultyFilter(e.target.value)}
              aria-label="Filter by difficulty"
            >
              <option value="">All Difficulty Levels</option>
              {DIFFICULTIES.map((level) => (
                <option key={level} value={level}>
                  {level}
                </option>
              ))}
            </select>

            <select
              className="form-control"
              value={skillFilter}
              onChange={(e) => setSkillFilter(e.target.value)}
              aria-label="Filter by missing skill"
            >
              <option value="">All Missing Skills</option>
              {missingSkills.map((skill) => (
                <option key={skill.skill_id} value={skill.skill_id}>
                  {skill.skill_name}
                </option>
              ))}
            </select>

            {(difficultyFilter || skillFilter) && (
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  setDifficultyFilter("");
                  setSkillFilter("");
                }}
              >
                Clear Filters
              </button>
            )}
          </div>
        </div>
      )}

      {loading ? (
        <LoadingSpinner message="Finding recommended courses..." />
      ) : !data ? (
        !notice && (
          <EmptyState
            title="No recommendations available"
            description="Complete your profile and select a target role to see personalized course matches."
            action={
              <Link to="/profile" className="btn btn-primary">
                Go to Profile
              </Link>
            }
          />
        )
      ) : data.missing_skill_count === 0 ? (
        <EmptyState
          title="No additional courses required"
          description={`You already match all required skills for ${data.role_name}.`}
          action={
            <Link to="/report" className="btn btn-primary">
              View Readiness Report
            </Link>
          }
        />
      ) : data.recommended_courses.length === 0 ? (
        <EmptyState
          title="No courses match these filters"
          description="Try clearing the difficulty or skill filter to view all recommended courses."
        />
      ) : (
        <div className="grid grid-2">
          {data.recommended_courses.map((course) => (
            <div key={course.course_id} className="course-card">
              <div className="course-card-header">
                <h3 style={{ margin: 0 }}>{course.title}</h3>
                <StatusBadge label={course.difficulty_level} />
              </div>

              <p style={{ margin: 0, fontSize: "0.92rem" }}>{course.description}</p>

              <div className="course-meta">
                <span>Estimated time: {course.estimated_hours} hrs</span>
              </div>

              <div className="skill-tags">
                {course.matched_missing_skills.map((skill) => (
                  <SkillTag key={skill.skill_id} name={skill.skill_name} variant="missing" />
                ))}
              </div>

              <div style={{ marginTop: "auto", paddingTop: "0.5rem" }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={startingId === course.course_id}
                  onClick={() => handleStartCourse(course.course_id)}
                >
                  {startingId === course.course_id ? "Starting..." : "Track This Course"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
