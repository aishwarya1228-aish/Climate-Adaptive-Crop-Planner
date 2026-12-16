import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, tokenStore } from "../api/client.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadUser = useCallback(async () => {
    if (!tokenStore.access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      setUser(await api.get("/users/me"));
    } catch (err) {
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUser();
    const onLogout = () => setUser(null);
    window.addEventListener("aci:logout", onLogout);
    return () => window.removeEventListener("aci:logout", onLogout);
  }, [loadUser]);

  const login = async (email, password) => {
    const tokens = await api.post("/auth/login", { email, password });
    tokenStore.set(tokens);
    await loadUser();
    return tokens;
  };

  const register = async (payload) => {
    const tokens = await api.post("/auth/register", payload);
    tokenStore.set(tokens);
    await loadUser();
    return tokens;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch (err) { /* token may already be expired */ }
    tokenStore.clear();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, reload: loadUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
