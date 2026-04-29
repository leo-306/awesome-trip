import { create } from "zustand";
import { persist } from "zustand/middleware";
import client from "../api/client";

interface User {
  id: number;
  username: string;
  email: string;
}

interface AuthState {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,

      login: async (email, password) => {
        const { data } = await client.post("/api/auth/login", { email, password });
        localStorage.setItem("access_token", data.access_token);
        set({ token: data.access_token });
        const me = await client.get("/api/auth/me");
        set({ user: me.data });
      },

      register: async (username, email, password) => {
        await client.post("/api/auth/register", { username, email, password });
      },

      logout: () => {
        localStorage.removeItem("access_token");
        set({ user: null, token: null });
      },

      fetchMe: async () => {
        const { data } = await client.get("/api/auth/me");
        set({ user: data });
      },
    }),
    { name: "auth-storage", partialize: (state) => ({ token: state.token }) }
  )
);
