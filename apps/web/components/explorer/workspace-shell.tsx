"use client";

import * as React from "react";
import {
  BookOpen,
  Check,
  LogOut,
  Menu,
  MessageSquare,
  Moon,
  Pencil,
  Plus,
  Send,
  Settings,
  ShieldCheck,
  Sun,
  Trash2,
  User as UserIcon,
  X,
  Zap,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ScopeSignalLogo } from "@/components/ui/logo";
import { type Gender } from "@/lib/api-client";
import { WorkspaceProvider, useWorkspace } from "@/lib/workspace-context";

const SELECT_CLS =
  "flex h-9 w-full rounded-md border border-[#E2DDD5] bg-white px-3 text-sm text-stone-900 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1E3A5F]/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100 dark:focus-visible:ring-blue-500/40";

import { ProjectDesk } from "./project-desk";

function WorkspaceInner({ explorer }: { explorer: React.ReactNode }) {
  const {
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
  } = useWorkspace();

  const [authMode, setAuthMode] = React.useState<"login" | "signup">("login");
  const [authError, setAuthError] = React.useState<string | null>(null);
  const [busy, setBusy] = React.useState(false);

  const [email, setEmail] = React.useState("");
  const [password, setPassword] = React.useState("");
  const [firstName, setFirstName] = React.useState("");
  const [lastName, setLastName] = React.useState("");
  const [gender, setGender] = React.useState<Gender>("prefer_not_to_say");
  const [age, setAge] = React.useState("25");

  const [draft, setDraft] = React.useState("");
  const [menuOpen, setMenuOpen] = React.useState(false);
  const [view, changeView] = React.useState<"chat" | "explorer" | "projects">(
    "projects",
  );
  function setView(next: typeof view) {
    changeView(next);
    setMenuOpen(false);
  }
  const [editingChatId, setEditingChatId] = React.useState<string | null>(null);
  const [editingTitle, setEditingTitle] = React.useState("");
  const [settingsOpen, setSettingsOpen] = React.useState(false);
  const [profileMsg, setProfileMsg] = React.useState<string | null>(null);
  const [currentPassword, setCurrentPassword] = React.useState("");
  const [newPassword, setNewPassword] = React.useState("");
  const [passwordMsg, setPasswordMsg] = React.useState<string | null>(null);

  function openSettings() {
    if (user) {
      setFirstName(user.first_name);
      setLastName(user.last_name);
      setGender(user.gender);
      setAge(String(user.age));
    }
    setProfileMsg(null);
    setPasswordMsg(null);
    setSettingsOpen(true);
  }

  async function handleAuthSubmit(e: React.FormEvent) {
    e.preventDefault();
    setAuthError(null);
    setBusy(true);
    try {
      if (authMode === "login") {
        await login(email, password);
      } else {
        await signup({
          email,
          password,
          first_name: firstName,
          last_name: lastName,
          gender,
          age: Number(age),
        });
      }
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Authentication failed",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleSendMessage(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.trim()) return;
    const text = draft;
    if (busy) return;
    setBusy(true);
    setAuthError(null);
    try {
      await sendMessage(text);
      setDraft("");
    } catch (err) {
      setAuthError(
        err instanceof Error ? err.message : "Message could not be saved.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    setProfileMsg(null);
    try {
      await updateProfile({
        first_name: firstName,
        last_name: lastName,
        gender,
        age: Number(age),
      });
      setProfileMsg("Profile saved.");
    } catch (err) {
      setProfileMsg(err instanceof Error ? err.message : "Update failed");
    }
  }

  async function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setPasswordMsg(null);
    try {
      await changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setPasswordMsg("Password updated.");
    } catch (err) {
      setPasswordMsg(err instanceof Error ? err.message : "Change failed");
    }
  }

  if (!user || !token) {
    const isSignup = authMode === "signup";
    return (
      <div className="relative flex min-h-screen overflow-hidden bg-[#F8F6F2] text-stone-900 dark:bg-[#0B111A] dark:text-slate-100">
        {/* Subtle warm-brown & cobalt-blue ambient wash */}
        <div className="pointer-events-none absolute -left-40 -top-40 h-[34rem] w-[34rem] rounded-full bg-[#1E3A5F]/10 blur-[120px] dark:bg-[#1D4ED8]/15" />
        <div className="pointer-events-none absolute -bottom-40 right-0 h-[32rem] w-[32rem] rounded-full bg-[#A67C52]/12 blur-[120px] dark:bg-[#8B5E3C]/12" />

        <div className="absolute right-6 top-6 z-20">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="flex h-9 w-9 items-center justify-center rounded-full border border-[#E2DDD5] bg-white/85 text-stone-700 shadow-sm backdrop-blur-md transition-colors hover:bg-white dark:border-slate-700 dark:bg-slate-900/85 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            {dark ? (
              <Sun className="h-4 w-4" strokeWidth={1.75} />
            ) : (
              <Moon className="h-4 w-4" strokeWidth={1.75} />
            )}
          </button>
        </div>

        {/* Left editorial panel */}
        <div className="relative z-10 hidden flex-col justify-between border-r border-[#E7E2DA] bg-white/50 p-14 backdrop-blur-sm dark:border-slate-800/80 dark:bg-slate-900/30 lg:flex lg:w-[50%]">
          <div className="flex items-center gap-3">
            <ScopeSignalLogo className="h-9 w-9 shadow-sm" />
            <span className="text-[15px] font-semibold tracking-tight">
              ScopeSignal
            </span>
          </div>

          <div className="max-w-md space-y-8">
            <div className="space-y-4">
              <h1 className="text-4xl font-semibold leading-[1.12] tracking-tight text-stone-900 dark:text-slate-50">
                Review the request. Check the signed scope.
              </h1>
              <p className="text-[15px] leading-7 text-stone-600 dark:text-slate-400">
                Evaluate requests against signed SOWs, amendments, and QA
                tickets—with decisions grounded in cited source excerpts.
              </p>
            </div>

            <div className="space-y-4 pt-2">
              {[
                {
                  icon: ShieldCheck,
                  label: "Private projects with invited reviewers",
                },
                {
                  icon: BookOpen,
                  label: "Exact source excerpts and revision history",
                },
                {
                  icon: Zap,
                  label: "Approval creates the right follow-up task",
                },
              ].map(({ icon: Icon, label }) => (
                <div key={label} className="flex items-center gap-3.5">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#E2DDD5] bg-white text-[#1E3A5F] dark:border-slate-800 dark:bg-slate-900 dark:text-[#C89B6E]">
                    <Icon className="h-4 w-4" strokeWidth={1.75} />
                  </div>
                  <span className="text-sm text-stone-600 dark:text-slate-300">
                    {label}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right auth panel */}
        <div className="relative z-10 flex flex-1 items-center justify-center p-6">
          <div className="w-full max-w-[420px] space-y-5">
            <div className="flex items-center gap-2.5 lg:hidden">
              <ScopeSignalLogo className="h-8 w-8" />
              <span className="text-[15px] font-semibold tracking-tight">
                ScopeSignal
              </span>
            </div>

            <div className="rounded-2xl border border-[#E2DDD5] bg-white/95 p-8 shadow-xl shadow-stone-900/5 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900/90 dark:shadow-black/40">
              {/* Apple-style sliding segmented control */}
              <div className="relative mb-6 grid grid-cols-2 rounded-xl bg-[#F2EFE9] p-1 dark:bg-slate-800/90">
                <div
                  className={`pointer-events-none absolute bottom-1 left-1 top-1 w-[calc(50%-4px)] rounded-lg bg-white shadow-sm transition-transform duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] dark:bg-slate-700 ${
                    isSignup ? "translate-x-full" : "translate-x-0"
                  }`}
                />
                {(["login", "signup"] as const).map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => {
                      setAuthMode(mode);
                      setAuthError(null);
                    }}
                    className={`relative z-10 rounded-lg py-2 text-xs font-medium transition-colors duration-200 ${
                      authMode === mode
                        ? "text-stone-900 dark:text-slate-50"
                        : "text-stone-500 hover:text-stone-800 dark:text-slate-400 dark:hover:text-slate-200"
                    }`}
                  >
                    {mode === "login" ? "Sign in" : "Create account"}
                  </button>
                ))}
              </div>

              <div className="mb-5">
                <h2 className="text-xl font-semibold tracking-tight text-stone-900 dark:text-slate-50">
                  {isSignup ? "Create your workspace" : "Welcome back"}
                </h2>
                <p className="mt-1 text-[13px] text-stone-500 dark:text-slate-400">
                  {isSignup
                    ? "Create an account to start a project or join a review."
                    : "Sign in to continue to your workspace."}
                </p>
              </div>

              <form onSubmit={handleAuthSubmit} className="space-y-3.5">
                {/* Smooth grid-row accordion so the form never jumps suddenly */}
                <div
                  className={`grid transition-[grid-template-rows,opacity] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)] ${
                    isSignup
                      ? "grid-rows-[1fr] opacity-100"
                      : "grid-rows-[0fr] opacity-0 pointer-events-none"
                  }`}
                >
                  <div className="overflow-hidden">
                    <div className="space-y-3.5 px-1 pb-1 pt-0.5">
                      <div className="grid grid-cols-2 gap-3">
                        <div className="space-y-1.5">
                          <Label htmlFor="firstName">First name</Label>
                          <Input
                            id="firstName"
                            placeholder="Ada"
                            value={firstName}
                            onChange={(e) => setFirstName(e.target.value)}
                            required={isSignup}
                            tabIndex={isSignup ? 0 : -1}
                          />
                        </div>
                        <div className="space-y-1.5">
                          <Label htmlFor="lastName">Last name</Label>
                          <Input
                            id="lastName"
                            placeholder="Lovelace"
                            value={lastName}
                            onChange={(e) => setLastName(e.target.value)}
                            required={isSignup}
                            tabIndex={isSignup ? 0 : -1}
                          />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div className="space-y-1.5">
                          <Label htmlFor="gender">Gender</Label>
                          <select
                            id="gender"
                            value={gender}
                            onChange={(e) =>
                              setGender(e.target.value as Gender)
                            }
                            className={SELECT_CLS}
                            tabIndex={isSignup ? 0 : -1}
                          >
                            <option value="prefer_not_to_say">
                              Prefer not to say
                            </option>
                            <option value="male">Male</option>
                            <option value="female">Female</option>
                            <option value="non-binary">Non-binary</option>
                          </select>
                        </div>
                        <div className="space-y-1.5">
                          <Label htmlFor="age">Age</Label>
                          <Input
                            id="age"
                            type="number"
                            min={13}
                            max={120}
                            value={age}
                            onChange={(e) => setAge(e.target.value)}
                            required={isSignup}
                            tabIndex={isSignup ? 0 : -1}
                          />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="email">Email address</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="you@company.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="password">Password</Label>
                  <Input
                    id="password"
                    type="password"
                    placeholder={isSignup ? "Min. 6 characters" : "••••••••"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </div>

                {authError && (
                  <div className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700 dark:border-red-900/50 dark:bg-red-950/40 dark:text-red-400">
                    {authError}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={busy}
                  className="mt-2 w-full rounded-lg bg-[#1E3A5F] py-2.5 text-sm font-medium text-white shadow-sm transition-all hover:bg-[#162D4A] active:scale-[0.99] disabled:opacity-60 dark:bg-[#2563EB] dark:hover:bg-[#1D4ED8]"
                >
                  {busy
                    ? "Please wait…"
                    : isSignup
                      ? "Create account"
                      : "Sign in"}
                </button>
              </form>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="app-frame flex h-screen overflow-hidden bg-[#F8F6F2] text-stone-900 dark:bg-[#0B111A] dark:text-slate-100">
      <div className="mobile-bar">
        <ScopeSignalLogo className="h-7 w-7" />
        <strong>ScopeSignal</strong>
        <button
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Workspace menu"
          aria-expanded={menuOpen}
        >
          <Menu size={20} />
        </button>
      </div>
      {/* Sidebar */}
      <aside
        data-open={menuOpen}
        className="app-rail flex w-64 shrink-0 flex-col border-r border-[#E7E2DA] bg-white dark:border-slate-800 dark:bg-[#111824]"
      >
        <div className="flex items-center justify-between border-b border-[#EDE8DF] px-4 py-3.5 dark:border-slate-800">
          <div className="flex items-center gap-2.5">
            <ScopeSignalLogo className="h-7 w-7" />
            <span className="text-[14px] font-semibold tracking-tight">
              ScopeSignal
            </span>
          </div>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="flex h-7 w-7 items-center justify-center rounded-md text-stone-500 transition-colors hover:bg-[#F2EFE9] hover:text-stone-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
          >
            {dark ? (
              <Sun className="h-4 w-4" strokeWidth={1.75} />
            ) : (
              <Moon className="h-4 w-4" strokeWidth={1.75} />
            )}
          </button>
        </div>

        <div className="space-y-1.5 p-3">
          <button
            className="project-nav"
            onClick={() => setView("projects")}
            aria-current={view === "projects" ? "page" : undefined}
          >
            Project reviews
          </button>
          <button
            type="button"
            onClick={() => {
              void createChat();
              setView("chat");
            }}
            className="flex w-full items-center gap-2.5 rounded-lg bg-[#1E3A5F] px-3 py-2 text-xs font-medium text-white shadow-sm transition-colors hover:bg-[#162D4A] dark:bg-[#2563EB] dark:hover:bg-[#1D4ED8]"
          >
            <Plus className="h-4 w-4" strokeWidth={1.75} />
            New Chat
          </button>
          <button
            type="button"
            onClick={() => setView(view === "explorer" ? "chat" : "explorer")}
            className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
              view === "explorer"
                ? "bg-[#F2EFE9] text-[#6F4E37] dark:bg-slate-800 dark:text-[#C89B6E]"
                : "text-stone-600 hover:bg-[#F5F2EC] hover:text-stone-900 dark:text-slate-300 dark:hover:bg-slate-800/70 dark:hover:text-white"
            }`}
          >
            <BookOpen className="h-4 w-4" strokeWidth={1.75} />
            {view === "explorer" ? "Back to Chat" : "Fixture Explorer"}
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-2 pb-2">
          <p className="px-2 py-2 text-[10px] font-semibold uppercase tracking-widest text-stone-400 dark:text-slate-500">
            Recent Chats
          </p>
          <div className="space-y-0.5">
            {chats.length === 0 && (
              <p className="px-2 py-1 text-[11px] text-stone-400 dark:text-slate-500">
                No chats yet.
              </p>
            )}
            {chats.map((c) => {
              const isEditing = editingChatId === c.chat_id;
              return (
                <div
                  key={c.chat_id}
                  className={`group flex items-center gap-1 rounded-lg px-2 py-1.5 transition-colors ${
                    activeChat?.chat_id === c.chat_id && view === "chat"
                      ? "bg-[#F2EFE9] font-medium text-stone-900 dark:bg-slate-800 dark:text-slate-50"
                      : "text-stone-600 hover:bg-[#F7F4EE] dark:text-slate-400 dark:hover:bg-slate-800/50"
                  }`}
                >
                  {isEditing ? (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        void renameChat(c.chat_id, editingTitle);
                        setEditingChatId(null);
                      }}
                      className="flex flex-1 items-center gap-1"
                    >
                      <input
                        value={editingTitle}
                        onChange={(e) => setEditingTitle(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === "Escape") setEditingChatId(null);
                        }}
                        autoFocus
                        className="h-6 min-w-0 flex-1 rounded border border-[#D8CBB8] bg-white px-1.5 text-[12px] text-stone-900 outline-none dark:border-slate-600 dark:bg-slate-900 dark:text-slate-100"
                      />
                      <button
                        type="submit"
                        aria-label="Save chat title"
                        className="flex h-6 w-6 items-center justify-center rounded text-[#1E3A5F] hover:bg-black/5 dark:text-blue-400 dark:hover:bg-white/10"
                      >
                        <Check className="h-3.5 w-3.5" strokeWidth={1.75} />
                      </button>
                    </form>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => {
                          void selectChat(c.chat_id);
                          setView("chat");
                        }}
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                      >
                        <MessageSquare
                          className="h-3.5 w-3.5 shrink-0 text-[#8B5E3C] dark:text-[#C89B6E]"
                          strokeWidth={1.75}
                        />
                        <span className="truncate text-[12px]">{c.title}</span>
                      </button>
                      <div className="flex shrink-0 items-center gap-0.5 opacity-0 transition-opacity group-hover:opacity-100">
                        <button
                          type="button"
                          aria-label="Rename chat"
                          onClick={() => {
                            setEditingChatId(c.chat_id);
                            setEditingTitle(c.title);
                          }}
                          className="flex h-6 w-6 items-center justify-center rounded text-stone-400 hover:bg-black/5 hover:text-stone-700 dark:hover:bg-white/10 dark:hover:text-slate-200"
                        >
                          <Pencil className="h-3 w-3" strokeWidth={1.75} />
                        </button>
                        <button
                          type="button"
                          aria-label="Delete chat"
                          onClick={() => void deleteChat(c.chat_id)}
                          className="flex h-6 w-6 items-center justify-center rounded text-stone-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/50 dark:hover:text-red-400"
                        >
                          <Trash2 className="h-3 w-3" strokeWidth={1.75} />
                        </button>
                      </div>
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        <div className="border-t border-[#EDE8DF] p-3 dark:border-slate-800">
          <div className="mb-2.5 flex items-center gap-2.5 px-1">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#EFE9DF] text-[#6F4E37] dark:bg-slate-800 dark:text-[#C89B6E]">
              <UserIcon className="h-3.5 w-3.5" strokeWidth={1.75} />
            </div>
            <div className="min-w-0">
              <p className="truncate text-[12px] font-medium">
                {user.first_name} {user.last_name}
              </p>
              <p className="truncate text-[10px] text-stone-400 dark:text-slate-500">
                {user.tenant_id}
              </p>
            </div>
          </div>
          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={openSettings}
              className="flex flex-1 items-center gap-2 rounded-lg border border-[#E2DDD5] px-2.5 py-1.5 text-[11px] font-medium text-stone-700 transition-colors hover:bg-[#F5F2EC] dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <Settings className="h-3.5 w-3.5" strokeWidth={1.75} />
              Admin Settings
            </button>
            <button
              type="button"
              onClick={() => void logout()}
              aria-label="Log out"
              className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#E2DDD5] text-stone-600 transition-colors hover:bg-red-50 hover:text-red-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-red-950/40 dark:hover:text-red-400"
            >
              <LogOut className="h-3.5 w-3.5" strokeWidth={1.75} />
            </button>
          </div>
        </div>
      </aside>

      {/* Main */}
      <main className="flex flex-1 flex-col overflow-hidden">
        {view === "projects" ? (
          <ProjectDesk userId={user.user_id} />
        ) : view === "explorer" ? (
          <div className="flex-1 overflow-y-auto p-6">{explorer}</div>
        ) : (
          <>
            <div className="flex-1 overflow-y-auto p-6">
              {!activeChat || activeChat.messages.length === 0 ? (
                <div className="flex h-full flex-col items-center justify-center text-center">
                  <ScopeSignalLogo className="mb-4 h-12 w-12 shadow-md" />
                  <h2 className="text-lg font-semibold tracking-tight">
                    Welcome, {user.first_name}
                  </h2>
                  <p className="mt-1.5 max-w-sm text-[13px] leading-6 text-stone-500 dark:text-slate-400">
                    Your workspace is isolated to tenant{" "}
                    <code className="rounded bg-[#EFE9DF] px-1.5 py-0.5 text-[11px] text-[#6F4E37] dark:bg-slate-800 dark:text-[#C89B6E]">
                      {user.tenant_id}
                    </code>
                    . Start a conversation or open the Fixture Explorer.
                  </p>
                </div>
              ) : (
                <div className="mx-auto max-w-2xl space-y-3">
                  {activeChat.messages.map((m) => (
                    <div
                      key={m.message_id}
                      className={`rounded-xl px-4 py-3 text-sm leading-6 ${
                        m.role === "user"
                          ? "ml-10 bg-[#1E3A5F] text-white dark:bg-[#2563EB]"
                          : "mr-10 border border-[#E7E2DA] bg-white dark:border-slate-800 dark:bg-[#111824]"
                      }`}
                    >
                      {m.content}
                    </div>
                  ))}
                </div>
              )}
            </div>
            {authError && <p role="alert">{authError}</p>}
            <div className="border-t border-[#E7E2DA] bg-white px-4 py-3 dark:border-slate-800 dark:bg-[#111824]">
              <form
                onSubmit={handleSendMessage}
                className="mx-auto flex max-w-2xl gap-2"
              >
                <Input
                  placeholder="Write a private project note…"
                  aria-label="Project note"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  className="text-sm"
                />
                <button
                  type="submit"
                  disabled={busy || !draft.trim()}
                  aria-label="Send"
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[#1E3A5F] text-white shadow-sm transition-colors hover:bg-[#162D4A] dark:bg-[#2563EB] dark:hover:bg-[#1D4ED8]"
                >
                  <Send className="h-4 w-4" strokeWidth={1.75} />
                </button>
              </form>
            </div>
          </>
        )}
      </main>

      {/* Settings Modal */}
      {settingsOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4 backdrop-blur-sm"
          onClick={(e) => {
            if (e.target === e.currentTarget) setSettingsOpen(false);
          }}
        >
          <div className="w-full max-w-lg rounded-2xl border border-[#E2DDD5] bg-white shadow-2xl dark:border-slate-800 dark:bg-[#111824]">
            <div className="flex items-center justify-between border-b border-[#EDE8DF] px-6 py-4 dark:border-slate-800">
              <h2 className="text-[15px] font-semibold tracking-tight">
                Admin &amp; Profile Settings
              </h2>
              <button
                type="button"
                onClick={() => setSettingsOpen(false)}
                aria-label="Close"
                className="flex h-7 w-7 items-center justify-center rounded-md text-stone-400 hover:bg-[#F2EFE9] hover:text-stone-900 dark:hover:bg-slate-800 dark:hover:text-white"
              >
                <X className="h-4 w-4" strokeWidth={1.75} />
              </button>
            </div>
            <div className="space-y-6 p-6">
              <form onSubmit={handleSaveProfile} className="space-y-4">
                <p className="text-[10px] font-semibold uppercase tracking-widest text-stone-400 dark:text-slate-500">
                  Profile
                </p>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="setFirst">First name</Label>
                    <Input
                      id="setFirst"
                      value={firstName}
                      onChange={(e) => setFirstName(e.target.value)}
                      required
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="setLast">Last name</Label>
                    <Input
                      id="setLast"
                      value={lastName}
                      onChange={(e) => setLastName(e.target.value)}
                      required
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="setGender">Gender</Label>
                    <select
                      id="setGender"
                      value={gender}
                      onChange={(e) => setGender(e.target.value as Gender)}
                      className={SELECT_CLS}
                    >
                      <option value="prefer_not_to_say">
                        Prefer not to say
                      </option>
                      <option value="male">Male</option>
                      <option value="female">Female</option>
                      <option value="non-binary">Non-binary</option>
                    </select>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="setAge">Age</Label>
                    <Input
                      id="setAge"
                      type="number"
                      min={13}
                      max={120}
                      value={age}
                      onChange={(e) => setAge(e.target.value)}
                      required
                    />
                  </div>
                </div>
                {profileMsg && (
                  <p className="text-[12px] text-[#1E3A5F] dark:text-[#60A5FA]">
                    {profileMsg}
                  </p>
                )}
                <Button type="submit" size="sm">
                  Save profile
                </Button>
              </form>

              <div className="border-t border-[#EDE8DF] pt-5 dark:border-slate-800">
                <form onSubmit={handleChangePassword} className="space-y-4">
                  <p className="text-[10px] font-semibold uppercase tracking-widest text-stone-400 dark:text-slate-500">
                    Change Password
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-1.5">
                      <Label htmlFor="curPass">Current password</Label>
                      <Input
                        id="curPass"
                        type="password"
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        required
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="newPass">New password</Label>
                      <Input
                        id="newPass"
                        type="password"
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        required
                      />
                    </div>
                  </div>
                  {passwordMsg && (
                    <p className="text-[12px] text-[#1E3A5F] dark:text-[#60A5FA]">
                      {passwordMsg}
                    </p>
                  )}
                  <Button type="submit" size="sm" variant="outline">
                    Update password
                  </Button>
                </form>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function WorkspaceShell({ explorer }: { explorer: React.ReactNode }) {
  return (
    <WorkspaceProvider>
      <WorkspaceInner explorer={explorer} />
    </WorkspaceProvider>
  );
}
