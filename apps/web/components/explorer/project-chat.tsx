"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Loader2, Send, Sparkles, Trash2 } from "lucide-react";
import { apiRequest, downloadFile, streamRequest, type Citation } from "@/lib/api-client";
import { CitationChip } from "./citation-chip";
import { VoiceInputButton } from "./voice-input";

type ProjectChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  created_at: string;
};

export function ProjectChat({ projectId }: { projectId: string }) {
  const base = "/api/projects/" + projectId + "/chat";
  const [messages, setMessages] = useState<ProjectChatMessage[] | null>(null);
  const [question, setQuestion] = useState("");
  const [temperature, setTemperature] = useState(0.1);
  const [streamingText, setStreamingText] = useState<string | null>(null);
  const [pendingUser, setPendingUser] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    apiRequest<ProjectChatMessage[]>(base)
      .then((rows) => {
        if (active) setMessages(rows);
      })
      .catch((err) => {
        if (active)
          setError(err instanceof Error ? err.message : "Failed to load chat.");
      });
    return () => {
      active = false;
    };
  }, [base]);

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || busy) return;
    setBusy(true);
    setError("");
    setPendingUser(trimmed);
    setStreamingText("");
    setQuestion("");
    try {
      const response = await streamRequest(base + "/stream", {
        method: "POST",
        body: JSON.stringify({ question: trimmed, temperature }),
      });
      if (!response.body) {
        throw new Error("Streaming not supported by browser.");
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let finished = false;

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const evt of events) {
          const line = evt
            .split("\n")
            .find((l) => l.startsWith("data: "));
          if (!line) continue;
          const payload = JSON.parse(line.slice(6));
          if (payload.type === "token") {
            setStreamingText((prev) => (prev ?? "") + payload.content);
          } else if (payload.type === "done") {
            finished = true;
            setMessages((prev) => [
              ...(prev ?? []),
              payload.user_message,
              payload.assistant_message,
            ]);
          } else if (payload.type === "error") {
            throw new Error(payload.detail || "Streaming failed.");
          }
        }
      }
      if (!finished) {
        const refreshed = await apiRequest<ProjectChatMessage[]>(base);
        setMessages(refreshed);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Chat request failed.");
    } finally {
      setPendingUser(null);
      setStreamingText(null);
      setBusy(false);
    }
  }

  async function handleClear() {
    if (busy) return;
    setError("");
    try {
      await apiRequest(base, { method: "DELETE" });
      setMessages([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clear chat.");
    }
  }

  async function handleDownloadCitation(citation: Citation) {
    if (!citation.file_id) return;
    setError("");
    try {
      const blob = await downloadFile(
        "/api/projects/" + projectId + "/files/" + citation.file_id,
      );
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = citation.filename;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Download failed.");
    }
  }

  const tempLabel =
    temperature <= 0.3
      ? "Focused"
      : temperature <= 0.7
        ? "Balanced"
        : "Creative";

  return (
    <section
      aria-label="Project AI chat"
      className="flex flex-col gap-4 rounded-xl border border-[#E2DDD5] bg-white p-4 dark:border-slate-800 dark:bg-[#111824]"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#EDE8DF] pb-3 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <Sparkles size={17} className="text-[#1E3A5F] dark:text-blue-400" />
          <div>
            <h2 className="text-sm font-semibold">Ask Project Evidence</h2>
            <p className="text-xs text-stone-500 dark:text-slate-400">
              Nomic embeddings + Groq streaming. Hover citations to preview,
              click to download original file.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 rounded-lg border border-[#E2DDD5] bg-[#FAF8F5] px-2.5 py-1 text-xs text-stone-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
            <span>Temp</span>
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              value={temperature}
              disabled={busy}
              aria-label="Temperature"
              onChange={(e) => setTemperature(Number(e.target.value))}
              className="h-1.5 w-20 accent-[#1E3A5F] dark:accent-blue-500"
            />
            <span className="w-16 text-right font-mono text-[11px]">
              {temperature.toFixed(1)} · {tempLabel}
            </span>
          </label>
          {messages && messages.length > 0 && (
            <button
              type="button"
              onClick={() => void handleClear()}
              disabled={busy}
              className="inline-flex items-center gap-1 rounded-md border border-[#E2DDD5] px-2.5 py-1 text-xs text-stone-600 hover:bg-stone-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <Trash2 size={12} /> Clear
            </button>
          )}
        </div>
      </div>

      {error && (
        <p className="feedback bad" role="alert">
          {error}
        </p>
      )}

      <div className="max-h-[420px] min-h-[200px] space-y-3 overflow-y-auto pr-1">
        {messages === null ? (
          <p className="text-xs text-stone-500">Loading chat history…</p>
        ) : messages.length === 0 && !pendingUser ? (
          <div className="py-10 text-center text-xs text-stone-500 dark:text-slate-400">
            Ask a question about uploaded files (English or Hinglish), e.g.{" "}
            <em>&ldquo;Is WhatsApp receipt included in phase 1?&rdquo;</em>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`rounded-xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "ml-10 bg-[#1E3A5F] text-white dark:bg-[#2563EB]"
                    : "mr-6 border border-[#E7E2DA] bg-[#FCFBF9] text-stone-900 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-100"
                }`}
              >
                <p
                  className={`whitespace-pre-wrap ${
                    msg.role === "user"
                      ? "!text-white"
                      : "text-stone-900 dark:text-slate-100"
                  }`}
                >
                  {msg.content}
                </p>
                {msg.role === "assistant" && msg.citations.length > 0 && (
                  <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-[#EDE8DF] pt-2.5 dark:border-slate-800">
                    <span className="text-[11px] font-medium text-stone-500 dark:text-slate-400">
                      Sources:
                    </span>
                    {msg.citations.map((c) => (
                      <CitationChip
                        key={`${msg.id}-${c.chunk_id}-${c.index}`}
                        citation={c}
                        onDownload={(item) => void handleDownloadCitation(item)}
                      />
                    ))}
                  </div>
                )}
              </div>
            ))}
            {pendingUser && (
              <div className="ml-10 rounded-xl bg-[#1E3A5F] px-4 py-3 text-sm leading-relaxed text-white dark:bg-[#2563EB]">
                <p className="whitespace-pre-wrap !text-white">{pendingUser}</p>
              </div>
            )}
            {streamingText !== null && (
              <div className="mr-6 rounded-xl border border-[#E7E2DA] bg-[#FCFBF9] px-4 py-3 text-sm leading-relaxed text-stone-900 dark:border-slate-800 dark:bg-slate-900/60 dark:text-slate-100">
                <p className="whitespace-pre-wrap text-stone-900 dark:text-slate-100">
                  {streamingText || "Thinking…"}
                </p>
              </div>
            )}
          </>
        )}
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about clauses, scope, or uploaded files…"
          aria-label="Ask project question"
          disabled={busy}
          className="h-10 flex-1 rounded-lg border border-[#E2DDD5] bg-white px-3 text-sm text-stone-900 outline-none focus:border-[#1E3A5F] dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
        />
        <VoiceInputButton
          currentText={question}
          onTextChange={setQuestion}
          onError={setError}
          disabled={busy}
        />
        <button
          type="submit"
          disabled={busy || !question.trim()}
          className="primary inline-flex items-center gap-1.5"
        >
          {busy ? <Loader2 size={15} className="animate-spin" /> : <Send size={15} />}
          {busy ? "Streaming…" : "Ask"}
        </button>
      </form>
    </section>
  );
}
