import apiClient from "./client";

export async function getRoles() {
  const { data } = await apiClient.get("/roles");
  return data;
}

export async function getSkills() {
  const { data } = await apiClient.get("/skills");
  return data;
}

export async function getCourses(params = {}) {
  const { data } = await apiClient.get("/courses", { params });
  return data;
}
