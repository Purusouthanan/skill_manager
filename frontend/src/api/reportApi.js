import { apiRequest } from "./client";

export function fetchLearnerReport(learnerId) {
  return apiRequest(`/api/v1/learners/${learnerId}/report`);
}
