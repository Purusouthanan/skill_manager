import { apiRequest } from "./client";

export function fetchProgress(learnerId) {
  return apiRequest(`/api/v1/learners/${learnerId}/progress`);
}

export function updateCourseProgress(learnerId, courseId, payload) {
  return apiRequest(`/api/v1/learners/${learnerId}/progress/${courseId}`, {
    method: "PUT",
    body: payload,
  });
}

export function upsertCourseAssessment(learnerId, courseId, score) {
  return apiRequest(`/api/v1/learners/${learnerId}/progress/${courseId}/assessment`, {
    method: "PUT",
    body: { score: Number(score) },
  });
}
