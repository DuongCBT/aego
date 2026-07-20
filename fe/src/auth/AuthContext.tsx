import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import * as authApi from "../api/auth";
import { clearTokens, getAccessToken } from "../api/client";

export interface AuthUser {
  id: string;
  workspaceId: string;
  username: string;
  email: string;
  fullName: string;
  roles: string[];
  permissions: string[];
}

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  hasPermission: (code: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

function toAuthUser(me: authApi.MeResponse): AuthUser {
  return {
    id: me.id,
    workspaceId: me.workspace_id,
    username: me.username,
    email: me.email,
    fullName: me.full_name,
    roles: me.roles,
    permissions: me.permissions,
  };
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const clearSession = useCallback(() => {
    clearTokens();
    setUser(null);
  }, []);

  // Restore session on load if a token is already stored (page refresh).
  useEffect(() => {
    let cancelled = false;
    async function restoreSession() {
      if (!getAccessToken()) {
        setIsLoading(false);
        return;
      }
      try {
        const me = await authApi.fetchMe();
        if (!cancelled) setUser(toAuthUser(me));
      } catch {
        if (!cancelled) clearSession();
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }
    void restoreSession();
    return () => {
      cancelled = true;
    };
  }, [clearSession]);

  // api/client.ts dispatches this after a failed silent-refresh (session
  // expired / revoked) so the app falls back to the login screen.
  useEffect(() => {
    const handler = () => clearSession();
    window.addEventListener("aego:unauthenticated", handler);
    return () => window.removeEventListener("aego:unauthenticated", handler);
  }, [clearSession]);

  const login = useCallback(async (email: string, password: string) => {
    const me = await authApi.login(email, password);
    setUser(toAuthUser(me));
  }, []);

  const logout = useCallback(async () => {
    await authApi.logout().catch(() => undefined);
    setUser(null);
  }, []);

  const hasPermission = useCallback((code: string) => user?.permissions.includes(code) ?? false, [user]);

  return (
    <AuthContext.Provider value={{ user, isLoading, login, logout, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
