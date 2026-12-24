import apiClient from "./client";

export async function getSkillGap(learnerId) {
  const { data } = await apiClient.get(`/learners/${learnerId}/skill-gap`);
  return data;
}
