"use client";

import * as React from "react";
import {
  apiRequest,
  type ChatDetail,
  type ChatSummary,
  type Gender,
  type UserProfile,
} from "@/lib/api-client";

const THEME_KEY = "scopesignal_theme";

interface SignupPayload {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  gender: Gender;
  age: number;
}

interface ProfilePayload {
  first_name: string;
  last_name: string;
  gender: Gender;
  age: number;
}

interface WorkspaceContextValue {
  token: string | null;
  user: UserProfile | null;
  dark: boolean;
  chats: ChatSummary[];
  activeChat: ChatDetail | null;
  toggleTheme: () => void;
  login: (email: string, password: string) => Promise<void>;
  signup: (payload: SignupPayload) => Promise<void>;
  logout: () => Promise<void>;
  createChat: () => Promise<void>;
  selectChat: (chatId: string) => Promise<void>;
  renameChat: (chatId: string, title: string) => Promise<void>;
  deleteChat: (chatId: string) => Promise<void>;
  sendMessage: (content: string) => Promise<void>;
  updateProfile: (payload: ProfilePayload) => Promise<void>;
  changePassword: (
    currentPassword: string,
    newPassword: string,
  ) => Promise<void>;
}

const WorkspaceContext = React.createContext<WorkspaceContextValue | null>(
  null,
);

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = React.useState<string | null>(null);
  const [user, setUser] = React.useState<UserProfile | null>(null);
  const [dark, setDark] = React.useState(
    () =>
      typeof window !== "undefined" &&
      localStorage.getItem(THEME_KEY) === "dark",
  );
  const [chats, setChats] = React.useState<ChatSummary[]>([]);
  const [activeChat, setActiveChat] = React.useState<ChatDetail | null>(null);

  const loadChats = React.useCallback(async () => {
    const list = await apiRequest<ChatSummary[]>("/api/chats", {});
    setChats(list);
  }, []);

  React.useEffect(() => {
    localStorage.removeItem("scopesignal_token");
    localStorage.removeItem("scopesignal_refresh_token");
    const reset = () => {
      setToken(null);
      setUser(null);
      setChats([]);
      setActiveChat(null);
    };
    window.addEventListener("scope:logout", reset);
    const isDark = localStorage.getItem(THEME_KEY) === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    apiRequest<UserProfile>("/api/auth/me")
      .then(async (profile) => {
        setUser(profile);
        setToken("session");
        await loadChats();
      })
      .catch(() => {});
    return () => window.removeEventListener("scope:logout", reset);
  }, [loadChats]);

  const toggleTheme = React.useCallback(() => {
    setDark((prev) => {
      const next = !prev;
      localStorage.setItem(THEME_KEY, next ? "dark" : "light");
      document.documentElement.classList.toggle("dark", next);
      return next;
    });
  }, []);

  const login = React.useCallback(
    async (email: string, password: string) => {
      const res = await apiRequest<{
        user: UserProfile;
      }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });

      setToken("session");
      setUser(res.user);
      await loadChats();
    },
    [loadChats],
  );

  const signup = React.useCallback(
    async (payload: SignupPayload) => {
      const res = await apiRequest<{
        user: UserProfile;
      }>("/api/auth/signup", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setToken("session");
      setUser(res.user);
      await loadChats();
    },
    [loadChats],
  );

  const logout = React.useCallback(async () => {
    if (token) await apiRequest("/api/auth/logout", { method: "POST" });
    setToken(null);
    setUser(null);
    setChats([]);
    setActiveChat(null);
  }, [token]);

  const createChat = React.useCallback(async () => {
    // Don't create a duplicate empty chat if the current view is already empty
    setActiveChat(null);
  }, []);

  const selectChat = React.useCallback(
    async (chatId: string) => {
      if (!token) return;
      const detail = await apiRequest<ChatDetail>(`/api/chats/${chatId}`, {});
      setActiveChat(detail);
    },
    [token],
  );

  const renameChat = React.useCallback(
    async (chatId: string, title: string) => {
      if (!token || !title.trim()) return;
      const updated = await apiRequest<ChatDetail>(`/api/chats/${chatId}`, {
        method: "PATCH",
        body: JSON.stringify({ title: title.trim() }),
      });
      if (activeChat?.chat_id === chatId) {
        setActiveChat(updated);
      }
      await loadChats();
    },
    [token, activeChat, loadChats],
  );

  const deleteChat = React.useCallback(
    async (chatId: string) => {
      if (!token) return;
      await apiRequest(`/api/chats/${chatId}`, { method: "DELETE" });
      if (activeChat?.chat_id === chatId) {
        setActiveChat(null);
      }
      await loadChats();
    },
    [token, activeChat, loadChats],
  );

  const sendMessage = React.useCallback(
    async (content: string) => {
      if (!token || !content.trim()) return;
      let targetId = activeChat?.chat_id;
      if (!targetId) {
        const created = await apiRequest<ChatDetail>("/api/chats", {
          method: "POST",
          body: JSON.stringify({ title: "New Chat" }),
        });
        targetId = created.chat_id;
        setActiveChat(created);
      }
      const updated = await apiRequest<ChatDetail>(
        `/api/chats/${targetId}/messages`,
        { method: "POST", body: JSON.stringify({ content: content.trim() }) },
      );
      setActiveChat(updated);
      await loadChats();
    },
    [token, activeChat, loadChats],
  );

  const updateProfile = React.useCallback(
    async (payload: ProfilePayload) => {
      if (!token) return;
      const updated = await apiRequest<UserProfile>("/api/auth/me", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      setUser(updated);
    },
    [token],
  );

  const changePassword = React.useCallback(
    async (currentPassword: string, newPassword: string) => {
      if (!token) return;
      await apiRequest("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      window.dispatchEvent(new Event("scope:logout"));
    },
    [token],
  );

  return (
    <WorkspaceContext.Provider
      value={{
        token,
        user,
        dark,
        chats,
        activeChat,
        toggleTheme,
        login,
        signup,
        logout,
        createChat,
        selectChat,
        renameChat,
        deleteChat,
        sendMessage,
        updateProfile,
        changePassword,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): WorkspaceContextValue {
  const ctx = React.useContext(WorkspaceContext);
  if (!ctx) {
    throw new Error("useWorkspace must be used inside WorkspaceProvider");
  }
  return ctx;
}
