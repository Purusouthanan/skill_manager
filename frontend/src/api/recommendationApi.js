import { apiRequest } from "./client";

export function fetchRecommendations(learnerId, filters = {}) {
  const query = new URLSearchParams();
  if (filters.difficulty_level) {
    query.set("difficulty_level", filters.difficulty_level);
  }
  if (filters.skill_id) {
    query.set("skill_id", String(filters.skill_id));
  }
  const qs = query.toString();
  return apiRequest(`/api/v1/learners/${learnerId}/recommendations${qs ? `?${qs}` : ""}`);
}
