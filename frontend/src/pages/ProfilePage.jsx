import { useCallback, useEffect, useState } from "react";
import { getRoles, getSkills } from "../api/catalogApi";
import { extractErrorMessage } from "../api/client";
import {
  addLearnerSkill,
  getLearnerProfile,
  removeLearnerSkill,
  setTargetRole,
  updateLearnerProfile,
} from "../api/learnerApi";
import ErrorBanner from "../components/ErrorBanner";
import LoadingSpinner from "../components/LoadingSpinner";
import SkillTag from "../components/SkillTag";
import { useAuth } from "../context/AuthContext";

export default function ProfilePage() {
  const { learner, updateLearnerInfo } = useAuth();
  const [profile, setProfile] = useState(null);
  const [roles, setRoles] = useState([]);
  const [skills, setSkills] = useState([]);
  const [catalogUnavailable, setCatalogUnavailable] = useState(false);

  const [fullName, setFullName] = useState("");
  const [educationLevel, setEducationLevel] = useState("");
  const [bio, setBio] = useState("");
  const [selectedRoleId, setSelectedRoleId] = useState("");
  const [selectedSkillId, setSelectedSkillId] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const profileData = await getLearnerProfile(learner.learner_id);
      setProfile(profileData);
      setFullName(profileData.full_name || "");
      setEducationLevel(profileData.education_level || "");
      setBio(profileData.bio || "");
      setSelectedRoleId(profileData.target_role_id ? String(profileData.target_role_id) : "");

      const [rolesRes, skillsRes] = await Promise.allSettled([getRoles(), getSkills()]);
      if (rolesRes.status === "fulfilled") {
        setRoles(rolesRes.value);
      }
      if (skillsRes.status === "fulfilled") {
        setSkills(skillsRes.value);
      }
      setCatalogUnavailable(rolesRes.status === "rejected" || skillsRes.status === "rejected");
    } catch (err) {
      setError(extractErrorMessage(err, "Unable to load learner profile."));
    } finally {
      setLoading(false);
    }
  }, [learner.learner_id]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSaveProfile = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const updated = await updateLearnerProfile(learner.learner_id, {
        full_name: fullName.trim(),
        education_level: educationLevel.trim() || null,
        bio: bio.trim() || null,
      });
      setProfile(updated);
      updateLearnerInfo({ full_name: updated.full_name });
      setSuccess("Profile details updated successfully.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleSaveRole = async (event) => {
    event.preventDefault();
    if (!selectedRoleId) return;
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      const result = await setTargetRole(learner.learner_id, selectedRoleId);
      setProfile((prev) => ({
        ...prev,
        target_role_id: result.target_role_id,
        target_role_name: result.target_role_name,
      }));
      setSuccess(`Target role updated to ${result.target_role_name}.`);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async (event) => {
    event.preventDefault();
    if (!selectedSkillId) return;
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      await addLearnerSkill(learner.learner_id, selectedSkillId);
      setSelectedSkillId("");
      await loadData();
      setSuccess("Skill added to your profile.");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveSkill = async (skillId) => {
    setError("");
    setSuccess("");
    try {
      await removeLearnerSkill(learner.learner_id, skillId);
      setProfile((prev) => ({
        ...prev,
        current_skills: prev.current_skills.filter((s) => s.skill_id !== skillId),
      }));
      setSuccess("Skill removed from your profile.");
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  if (loading) {
    return <LoadingSpinner message="Loading profile..." />;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Learner Profile</h1>
          <p className="page-subtitle">Manage your personal details, target career role, and current skills.</p>
        </div>
      </div>

      <ErrorBanner message={error} onDismiss={() => setError("")} />
      <ErrorBanner message={success} variant="success" onDismiss={() => setSuccess("")} />
      {catalogUnavailable && (
        <ErrorBanner
          variant="info"
          message="Catalog endpoints (/api/v1/roles, /api/v1/skills) are not yet available. You can enter a numeric ID manually to test target role or skill assignment."
        />
      )}

      <div className="grid grid-2">
        <div className="card">
          <h2 className="card-title">Personal Information</h2>
          <form onSubmit={handleSaveProfile}>
            <div className="form-group">
              <label htmlFor="profile-name" className="form-label">
                Full Name
              </label>
              <input
                id="profile-name"
                type="text"
                className="form-control"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-email" className="form-label">
                Email (read-only)
              </label>
              <input
                id="profile-email"
                type="email"
                className="form-control"
                value={profile?.email || ""}
                disabled
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-edu" className="form-label">
                Education Level / Department
              </label>
              <input
                id="profile-edu"
                type="text"
                className="form-control"
                value={educationLevel}
                onChange={(e) => setEducationLevel(e.target.value)}
                placeholder="e.g., B.E. Computer Science"
              />
            </div>

            <div className="form-group">
              <label htmlFor="profile-bio" className="form-label">
                Short Bio
              </label>
              <textarea
                id="profile-bio"
                className="form-control"
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Share your career goals..."
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : "Save Profile"}
            </button>
          </form>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="card">
            <h2 className="card-title">Active Target Career Role</h2>
            <p className="text-muted">
              Current target:{" "}
              <strong>{profile?.target_role_name || "No target role selected"}</strong>
            </p>
            <form onSubmit={handleSaveRole} className="inline-form">
              {roles.length > 0 ? (
                <select
                  className="form-control"
                  value={selectedRoleId}
                  onChange={(e) => setSelectedRoleId(e.target.value)}
                  aria-label="Target role"
                  required
                >
                  <option value="">Select a role...</option>
                  {roles.map((role) => (
                    <option key={role.role_id} value={role.role_id}>
                      {role.role_name}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min="1"
                  className="form-control"
                  placeholder="Role ID (e.g., 1)"
                  value={selectedRoleId}
                  onChange={(e) => setSelectedRoleId(e.target.value)}
                  required
                />
              )}
              <button type="submit" className="btn btn-primary" disabled={saving}>
                Update Role
              </button>
            </form>
          </div>

          <div className="card">
            <h2 className="card-title">Current Skills</h2>
            <form onSubmit={handleAddSkill} className="inline-form" style={{ marginBottom: "1rem" }}>
              {skills.length > 0 ? (
                <select
                  className="form-control"
                  value={selectedSkillId}
                  onChange={(e) => setSelectedSkillId(e.target.value)}
                  aria-label="Skill to add"
                  required
                >
                  <option value="">Select a skill...</option>
                  {skills.map((skill) => (
                    <option key={skill.skill_id} value={skill.skill_id}>
                      {skill.skill_name}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min="1"
                  className="form-control"
                  placeholder="Skill ID (e.g., 1)"
                  value={selectedSkillId}
                  onChange={(e) => setSelectedSkillId(e.target.value)}
                  required
                />
              )}
              <button type="submit" className="btn btn-secondary" disabled={saving}>
                Add Skill
              </button>
            </form>

            {profile?.current_skills?.length ? (
              <div className="skill-tags">
                {profile.current_skills.map((skill) => (
                  <SkillTag
                    key={skill.skill_id}
                    name={skill.skill_name}
                    variant={skill.acquired_source === "CourseCompletion" ? "matched" : "neutral"}
                    meta={skill.acquired_source === "CourseCompletion" ? "Completed" : "Manual"}
                    onRemove={() => handleRemoveSkill(skill.skill_id)}
                  />
                ))}
              </div>
            ) : (
              <p className="text-muted">No skills added yet.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
