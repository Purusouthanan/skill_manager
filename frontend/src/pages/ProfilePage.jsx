import { useCallback, useEffect, useState } from "react";
import { fetchCourses, fetchRoles, fetchSkills } from "../api/catalogApi";
import {
  addLearnerSkill,
  fetchLearnerProfile,
  recordCompletedCourse,
  removeLearnerSkill,
  updateLearnerProfile,
  updateTargetRole,
} from "../api/learnerApi";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import SkillTag from "../components/SkillTag";
import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { user, updateSessionName } = useAuth();
  const learnerId = user?.learner_id;

  const [profile, setProfile] = useState(null);
  const [roles, setRoles] = useState([]);
  const [allSkills, setAllSkills] = useState([]);
  const [allCourses, setAllCourses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState("");

  const [fullName, setFullName] = useState("");
  const [educationLevel, setEducationLevel] = useState("");
  const [bio, setBio] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [selectedSkillId, setSelectedSkillId] = useState("");
  const [completedCourseId, setCompletedCourseId] = useState("");
  const [completedCourseScore, setCompletedCourseScore] = useState("80");
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    if (!learnerId) return;
    setLoading(true);
    setError(null);
    try {
      const [profileData, rolesData, skillsData, coursesData] = await Promise.all([
        fetchLearnerProfile(learnerId),
        fetchRoles(),
        fetchSkills(),
        fetchCourses(),
      ]);
      setProfile(profileData);
      setRoles(rolesData || []);
      setAllSkills(skillsData || []);
      setAllCourses(coursesData || []);
      setFullName(profileData.full_name || "");
      setEducationLevel(profileData.education_level || "");
      setBio(profileData.bio || "");
      setSelectedRoleId(
        profileData.target_role_id ? String(profileData.target_role_id) : ""
      );
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, [learnerId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const showNotice = (message) => {
    setNotice(message);
    setError(null);
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (!fullName.trim()) {
      setError("Full name is required.");
      return;
    }
    setSaving(true);
    try {
      const updated = await updateLearnerProfile(learnerId, {
        full_name: fullName.trim(),
        education_level: educationLevel.trim() || null,
        bio: bio.trim() || null,
      });
      setProfile(updated);
      updateSessionName(updated.full_name);
      showNotice("Profile details saved.");
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleSaveTargetRole = async (e) => {
    e.preventDefault();
    if (!selectedRoleId) {
      setError("Please select a target career role before saving.");
      return;
    }
    setSaving(true);
    try {
      await updateTargetRole(learnerId, Number(selectedRoleId));
      await loadData();
      showNotice("Active target career role updated.");
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async (e) => {
    e.preventDefault();
    if (!selectedSkillId) return;
    setSaving(true);
    try {
      await addLearnerSkill(learnerId, Number(selectedSkillId));
      setSelectedSkillId("");
      await loadData();
      showNotice("Skill added to your profile.");
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveSkill = async (skillId) => {
    setSaving(true);
    try {
      await removeLearnerSkill(learnerId, skillId);
      await loadData();
      showNotice("Skill removed. Skill Gap Analysis will reflect this immediately.");
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  const handleRecordCompletedCourse = async (e) => {
    e.preventDefault();
    if (!completedCourseId) return;
    const score = Number(completedCourseScore);
    if (!Number.isInteger(score) || score < 60 || score > 100) {
      setError("Assessment score for a completed course must be an integer between 60 and 100 (BR-08).");
      return;
    }
    setSaving(true);
    try {
      await recordCompletedCourse(learnerId, {
        course_id: Number(completedCourseId),
        assessment_score: score,
      });
      setCompletedCourseId("");
      await loadData();
      showNotice("Completed course recorded and mapped skills synchronized.");
    } catch (err) {
      setError(err);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading learner profile..." />;
  }

  const currentSkillIds = new Set(
    (profile?.current_skills || []).map((s) => s.skill_id)
  );
  const availableSkills = allSkills.filter((s) => !currentSkillIds.has(s.skill_id));
  const completedIds = new Set(profile?.completed_course_ids || []);
  const availableCourses = allCourses.filter((c) => !completedIds.has(c.course_id));

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Learner Profile</h1>
          <p className="page-subtitle">
            Manage your details, current skills, active target career role, and completed courses.
          </p>
        </div>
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

      <div className="two-col-grid">
        <section className="card">
          <h2>Personal Information</h2>
          <form onSubmit={handleSaveProfile} className="form-stack">
            <div className="form-group">
              <label htmlFor="profile-name">Full Name</label>
              <input
                id="profile-name"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-email">Email Address (read-only)</label>
              <input
                id="profile-email"
                type="email"
                value={profile?.email || ""}
                disabled
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-education">Education Level / Department</label>
              <input
                id="profile-education"
                type="text"
                value={educationLevel}
                onChange={(e) => setEducationLevel(e.target.value)}
                placeholder="e.g., B.E. Computer Science"
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-bio">Short Bio</label>
              <textarea
                id="profile-bio"
                rows={3}
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Tell us about your learning goals..."
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              Save Profile
            </button>
          </form>
        </section>

        <section className="card">
          <h2>Active Target Career Role</h2>
          <p className="muted">
            Select exactly one active target role (BR-01). Switching roles immediately updates
            your skill gap analysis.
          </p>
          <form onSubmit={handleSaveTargetRole} className="form-stack">
            <div className="form-group">
              <label htmlFor="target-role">Target Career Role</label>
              <select
                id="target-role"
                value={selectedRoleId}
                onChange={(e) => setSelectedRoleId(e.target.value)}
              >
                <option value="">-- Select a target role --</option>
                {roles.map((role) => (
                  <option key={role.role_id} value={role.role_id}>
                    {role.role_name}
                  </option>
                ))}
              </select>
            </div>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              Save Target Role
            </button>
          </form>

          <hr className="divider" />

          <h3>Current Skills ({profile?.current_skills?.length || 0})</h3>
          <form onSubmit={handleAddSkill} className="inline-form">
            <select
              aria-label="Select skill to add"
              value={selectedSkillId}
              onChange={(e) => setSelectedSkillId(e.target.value)}
            >
              <option value="">-- Add canonical skill --</option>
              {availableSkills.map((skill) => (
                <option key={skill.skill_id} value={skill.skill_id}>
                  {skill.skill_name}
                  {skill.category ? ` (${skill.category})` : ""}
                </option>
              ))}
            </select>
            <button
              type="submit"
              className="btn btn-secondary"
              disabled={!selectedSkillId || saving}
            >
              Add Skill
            </button>
          </form>

          <div className="tag-list">
            {profile?.current_skills?.length ? (
              profile.current_skills.map((skill) => (
                <SkillTag
                  key={skill.skill_id}
                  name={skill.skill_name}
                  variant="neutral"
                  source={skill.acquired_source}
                  onRemove={() => handleRemoveSkill(skill.skill_id)}
                />
              ))
            ) : (
              <p className="muted">No skills added yet.</p>
            )}
          </div>
        </section>
      </div>

      <section className="card">
        <h2>Previously Completed Courses ({profile?.completed_course_ids?.length || 0})</h2>
        <p className="muted">
          Recording a previously completed course requires a passing assessment score (60–100)
          and automatically syncs its mapped skills to your profile.
        </p>
        <form onSubmit={handleRecordCompletedCourse} className="inline-form inline-form-wrap">
          <select
            aria-label="Select completed course"
            value={completedCourseId}
            onChange={(e) => setCompletedCourseId(e.target.value)}
          >
            <option value="">-- Select course --</option>
            {availableCourses.map((course) => (
              <option key={course.course_id} value={course.course_id}>
                {course.title} ({course.difficulty_level})
              </option>
            ))}
          </select>
          <input
            type="number"
            min="60"
            max="100"
            aria-label="Assessment score (60 to 100)"
            placeholder="Score (60-100)"
            value={completedCourseScore}
            onChange={(e) => setCompletedCourseScore(e.target.value)}
            className="input-sm"
          />
          <button
            type="submit"
            className="btn btn-secondary"
            disabled={!completedCourseId || saving}
          >
            Record Completed
          </button>
        </form>
      </section>
    </div>
  );
}
