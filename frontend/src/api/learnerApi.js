import { apiRequest } from "./client";

export function fetchLearnerProfile(learnerId) {
  return apiRequest(`/api/v1/learners/${learnerId}`);
}

export function updateLearnerProfile(learnerId, payload) {
  return apiRequest(`/api/v1/learners/${learnerId}`, {
    method: "PUT",
    body: payload,
  });
}

export function updateTargetRole(learnerId, roleId) {
  return apiRequest(`/api/v1/learners/${learnerId}/target-role`, {
    method: "PUT",
    body: { role_id: Number(roleId) },
  });
}

export function addLearnerSkill(learnerId, skillId) {
  return apiRequest(`/api/v1/learners/${learnerId}/skills`, {
    method: "POST",
    body: { skill_id: Number(skillId) },
  });
}

export function removeLearnerSkill(learnerId, skillId) {
  return apiRequest(`/api/v1/learners/${learnerId}/skills/${skillId}`, {
    method: "DELETE",
  });
}

export function recordCompletedCourse(learnerId, payload) {
  return apiRequest(`/api/v1/learners/${learnerId}/completed-courses`, {
    method: "POST",
    body: payload,
  });
}
