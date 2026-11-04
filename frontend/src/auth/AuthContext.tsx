// Who is logged in. The server is the only source of truth (GET /api/auth/me/).
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, type ReactNode } from "react";

import { ApiError, api } from "../api/client";
import type { MenuItem, Me } from "../api/types";

interface Auth {
  user: Me | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  can: (item: MenuItem) => boolean;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const me = useQuery({
    queryKey: ["me"],
    retry: false,
    staleTime: Infinity,
    queryFn: async () => {
      try {
        return await api.get<Me>("/auth/me/");
      } catch (error) {
        if (error instanceof ApiError && error.code === "not_authenticated") return null;
        throw error;
      }
    },
  });
  const user = me.data ?? null;
  // Remove old data of the previous user, but keep the "me" query (the screen is watching it).
  const forgetData = () => queryClient.removeQueries({ predicate: (q) => q.queryKey[0] !== "me" });

  const value: Auth = {
    user,
    loading: me.isPending,
    can: (item) => !!user && user.menu.includes(item),
    login: async (username, password) => {
      const data = await api.post<Me>("/auth/login/", { username, password });
      forgetData();
      queryClient.setQueryData(["me"], data);
    },
    logout: async () => {
      await api.post("/auth/logout/");
      forgetData();
      queryClient.setQueryData(["me"], null);
    },
  };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): Auth {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
