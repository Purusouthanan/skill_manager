import { apiRequest } from "./client";

export function fetchRoles() {
  return apiRequest("/api/v1/roles");
}

export function fetchSkills() {
  return apiRequest("/api/v1/skills");
}

export function fetchCourses(params = {}) {
  const query = new URLSearchParams();
  if (params.skill_id) query.set("skill_id", String(params.skill_id));
  if (params.difficulty_level) query.set("difficulty_level", params.difficulty_level);
  const qs = query.toString();
  return apiRequest(`/api/v1/courses${qs ? `?${qs}` : ""}`);
}

export function checkHealth() {
  return apiRequest("/api/v1/health");
}
