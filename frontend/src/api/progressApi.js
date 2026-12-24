import apiClient from "./client";

export async function getProgress(learnerId) {
  const { data } = await apiClient.get(`/learners/${learnerId}/progress`);
  return data;
}

export async function updateCourseProgress(learnerId, courseId, payload) {
  const body = { status: payload.status };
  if (payload.progress_pct !== undefined && payload.progress_pct !== null && payload.progress_pct !== "") {
    body.progress_pct = Number(payload.progress_pct);
  }
  const { data } = await apiClient.put(`/learners/${learnerId}/progress/${courseId}`, body);
  return data;
}

export async function updateCourseAssessment(learnerId, courseId, score) {
  const { data } = await apiClient.put(`/learners/${learnerId}/progress/${courseId}/assessment`, {
    score: Number(score),
  });
  return data;
}
