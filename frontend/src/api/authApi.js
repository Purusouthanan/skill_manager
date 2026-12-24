import apiClient from "./client";

export async function registerLearner({ full_name, email, password }) {
  const { data } = await apiClient.post("/auth/register", {
    full_name,
    email,
    password,
  });
  return data;
}

export async function loginLearner({ email, password }) {
  const { data } = await apiClient.post("/auth/login", {
    email,
    password,
  });
  return data;
}
