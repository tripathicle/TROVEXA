import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { api, tokenStore } from "./api";
import type { User } from "./types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

async function fetchCsrfToken(): Promise<string> {
  const { data } = await api.get<{ csrf_token: string }>("/auth/csrf");
  return data.csrf_token;
}

async function fetchCurrentUser(): Promise<User> {
  const { data } = await api.get<User>("/auth/me");
  return data;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    async function bootstrap() {
      try {
        const csrf = await fetchCsrfToken();
        const { data } = await api.post<{ access_token: string }>("/auth/refresh", null, {
          headers: { "X-CSRF-Token": csrf },
        });
        tokenStore.set(data.access_token);
        const current = await fetchCurrentUser();
        if (active) {
          setUser(current);
        }
      } catch {
        tokenStore.set(null);
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void bootstrap();
    return () => {
      active = false;
    };
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await api.post<{ access_token: string }>("/auth/login", {
      email,
      password,
    });
    tokenStore.set(data.access_token);
    setUser(await fetchCurrentUser());
  }, []);

  const register = useCallback(
    async (email: string, password: string, fullName: string) => {
      await api.post("/auth/register", { email, password, full_name: fullName });
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(async () => {
    try {
      const csrf = await fetchCsrfToken();
      await api.post("/auth/logout", null, { headers: { "X-CSRF-Token": csrf } });
    } finally {
      tokenStore.set(null);
      setUser(null);
    }
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, register, logout }),
    [user, loading, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
