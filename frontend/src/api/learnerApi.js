import apiClient from "./client";

export async function getLearnerProfile(learnerId) {
  const { data } = await apiClient.get(`/learners/${learnerId}`);
  return data;
}

export async function updateLearnerProfile(learnerId, payload) {
  const { data } = await apiClient.put(`/learners/${learnerId}`, payload);
  return data;
}

export async function setTargetRole(learnerId, roleId) {
  const { data } = await apiClient.put(`/learners/${learnerId}/target-role`, {
    role_id: Number(roleId),
  });
  return data;
}

export async function addLearnerSkill(learnerId, skillId) {
  const { data } = await apiClient.post(`/learners/${learnerId}/skills`, {
    skill_id: Number(skillId),
  });
  return data;
}

export async function removeLearnerSkill(learnerId, skillId) {
  await apiClient.delete(`/learners/${learnerId}/skills/${skillId}`);
}

export async function recordCompletedCourse(learnerId, courseId, assessmentScore) {
  const { data } = await apiClient.post(`/learners/${learnerId}/completed-courses`, {
    course_id: Number(courseId),
    assessment_score: Number(assessmentScore),
  });
  return data;
}
