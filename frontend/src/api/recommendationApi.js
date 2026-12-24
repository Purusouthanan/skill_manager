import apiClient from "./client";

export async function getRecommendations(learnerId, { difficulty_level, skill_id } = {}) {
  const params = {};
  if (difficulty_level) {
    params.difficulty_level = difficulty_level;
  }
  if (skill_id) {
    params.skill_id = Number(skill_id);
  }
  const { data } = await apiClient.get(`/learners/${learnerId}/recommendations`, { params });
  return data;
}
