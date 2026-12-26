"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { fetchProfile } from "@/lib/api";
import type { ProfileResponse } from "@/lib/types";

const TOKEN_KEY = "twiggy_genie_token";

interface AuthContextValue {
  token: string | null;
  profile: ProfileResponse | null;
  loading: boolean;
  setToken: (token: string | null) => void;
  refreshProfile: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [profile, setProfile] = useState<ProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const loadProfile = useCallback(async (tok: string) => {
    try {
      const p = await fetchProfile(tok);
      setProfile(p);
    } catch {
      setProfile(null);
      setTokenState(null);
      if (typeof window !== "undefined") {
        window.sessionStorage.removeItem(TOKEN_KEY);
      }
    }
  }, []);

  useEffect(() => {
    const saved =
      typeof window !== "undefined"
        ? window.sessionStorage.getItem(TOKEN_KEY)
        : null;
    if (saved) {
      setTokenState(saved);
      loadProfile(saved).finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, [loadProfile]);

  const setToken = useCallback(
    (next: string | null) => {
      setTokenState(next);
      if (typeof window !== "undefined") {
        if (next) window.sessionStorage.setItem(TOKEN_KEY, next);
        else window.sessionStorage.removeItem(TOKEN_KEY);
      }
      if (next) {
        void loadProfile(next);
      } else {
        setProfile(null);
      }
    },
    [loadProfile]
  );

  const refreshProfile = useCallback(async () => {
    if (token) await loadProfile(token);
  }, [token, loadProfile]);

  const logout = useCallback(() => {
    setToken(null);
  }, [setToken]);

  return (
    <AuthContext.Provider
      value={{ token, profile, loading, setToken, refreshProfile, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
