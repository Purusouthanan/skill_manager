import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { loginLearner, registerLearner } from "../api/authApi";
import {
  clearStoredSession,
  getStoredLearner,
  getStoredToken,
  setStoredSession,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken());
  const [learner, setLearner] = useState(() => getStoredLearner());

  const saveAuth = useCallback((authPayload) => {
    const learnerInfo = {
      learner_id: authPayload.learner_id,
      full_name: authPayload.full_name,
      email: authPayload.email,
    };
    setStoredSession(authPayload.access_token, learnerInfo);
    setToken(authPayload.access_token);
    setLearner(learnerInfo);
  }, []);

  const login = useCallback(
    async (credentials) => {
      const data = await loginLearner(credentials);
      saveAuth(data);
      return data;
    },
    [saveAuth]
  );

  const register = useCallback(
    async (payload) => {
      const data = await registerLearner(payload);
      saveAuth(data);
      return data;
    },
    [saveAuth]
  );

  const updateLearnerInfo = useCallback((updates) => {
    setLearner((prev) => {
      if (!prev) return prev;
      const merged = { ...prev, ...updates };
      setStoredSession(null, merged);
      return merged;
    });
  }, []);

  const logout = useCallback(() => {
    clearStoredSession();
    setToken(null);
    setLearner(null);
  }, []);

  const value = useMemo(
    () => ({
      token,
      learner,
      isAuthenticated: Boolean(token && learner?.learner_id),
      login,
      register,
      logout,
      updateLearnerInfo,
    }),
    [token, learner, login, register, logout, updateLearnerInfo]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return context;
}
