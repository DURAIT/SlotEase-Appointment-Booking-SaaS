import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { AuthResponse, Business, RegisterInput, User } from "./types";

const TOKEN_KEY = "slotease_token";

type AuthValue = {
  token: string | null;
  user: User | null;
  business: Business | null;
  timezone: string;
  ready: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (input: RegisterInput) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthValue | null>(null);

function storeSession(data: AuthResponse, setToken: (token: string) => void, setSession: (data: AuthResponse) => void) {
  localStorage.setItem(TOKEN_KEY, data.access_token);
  setToken(data.access_token);
  setSession(data);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [session, setSession] = useState<AuthResponse | null>(null);
  const [ready, setReady] = useState(() => localStorage.getItem(TOKEN_KEY) === null);

  useEffect(() => {
    if (!token) {
      setSession(null);
      setReady(true);
      return;
    }
    let cancelled = false;
    api<AuthResponse>("/auth/me", {}, token)
      .then((data) => {
        if (!cancelled) {
          setSession({ ...data, access_token: token });
        }
      })
      .catch(() => {
        localStorage.removeItem(TOKEN_KEY);
        if (!cancelled) {
          setToken(null);
          setSession(null);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setReady(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  const value = useMemo<AuthValue>(
    () => ({
      token,
      user: session?.user ?? null,
      business: session?.business ?? null,
      timezone: session?.timezone || "Asia/Kolkata",
      ready,
      async login(email, password) {
        const data = await api<AuthResponse>("/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });
        storeSession(data, setToken, setSession);
      },
      async register(input) {
        const data = await api<AuthResponse>("/auth/register", {
          method: "POST",
          body: JSON.stringify(input),
        });
        storeSession(data, setToken, setSession);
      },
      logout() {
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setSession(null);
      },
    }),
    [token, session, ready],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return value;
}
