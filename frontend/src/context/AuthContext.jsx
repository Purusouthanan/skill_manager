import { createContext, useCallback, useContext, useMemo, useState } from "react";
import { loginLearner, registerLearner } from "../api/authApi";
import {
  clearStoredSession,
  getStoredToken,
  getStoredUser,
  setStoredSession,
} from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => (getStoredToken() ? getStoredUser() : null));
  const [authLoading, setAuthLoading] = useState(false);

  const login = useCallback(async ({ email, password }) => {
    setAuthLoading(true);
    try {
      const session = await loginLearner({ email, password });
      setStoredSession(session);
      setUser({
        learner_id: session.learner_id,
        full_name: session.full_name,
        email: session.email,
      });
      return session;
    } finally {
      setAuthLoading(false);
    }
  }, []);

  const register = useCallback(async ({ full_name, email, password }) => {
    setAuthLoading(true);
    try {
      const session = await registerLearner({ full_name, email, password });
      setStoredSession(session);
      setUser({
        learner_id: session.learner_id,
        full_name: session.full_name,
        email: session.email,
      });
      return session;
    } finally {
      setAuthLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    clearStoredSession();
    setUser(null);
  }, []);

  const updateSessionName = useCallback((fullName) => {
    setUser((prev) => {
      if (!prev) return prev;
      const updated = { ...prev, full_name: fullName };
      localStorage.setItem("skillgap_learner_session", JSON.stringify(updated));
      return updated;
    });
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user && getStoredToken()),
      authLoading,
      login,
      register,
      logout,
      updateSessionName,
    }),
    [user, authLoading, login, register, logout, updateSessionName]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
