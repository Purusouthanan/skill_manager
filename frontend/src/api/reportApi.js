import apiClient from "./client";

export async function getLearnerReport(learnerId) {
  const { data } = await apiClient.get(`/learners/${learnerId}/report`);
  return data;
}
