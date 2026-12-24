import { apiRequest } from "./client";

export function fetchSkillGap(learnerId) {
  return apiRequest(`/api/v1/learners/${learnerId}/skill-gap`);
}
