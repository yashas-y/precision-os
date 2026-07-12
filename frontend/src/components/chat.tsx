"use client";

/** Chat panel: message thread, agent-trace chips, citations, composer. */

import { api } from "@/lib/api";
import type { ChatMessage, ChatSession } from "@/lib/types";
import clsx from "clsx";
import { Bot, ChevronDown, ChevronRight, Loader2, Plus, Send, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { CitationList } from "./cards";
import { Markdown } from "./ui";

const SUGGESTIONS = [
  "What changed since my last blood test?",
  "Explain my ferritin",
  "Which medications affect my kidneys?",
  "Show all abnormal liver labs",
  "What questions should I ask my cardiologist?",
  "Summarize my MRI",
];

function AgentTrace({ message }: { message: ChatMessage }) {
  const [open, setOpen] = useState(false);
  if (!message.agent_trace?.length) return null;
  return (
    <div className="mt-3 border-t border-edge pt-2">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-ink-muted hover:text-ink-secondary"
      >
        {open ? <ChevronDown className="h-3 w-3" /> : <ChevronRight className="h-3 w-3" />}
        {message.agent_trace.length} agent{message.agent_trace.length > 1 ? "s" : ""} consulted
        <span className="ml-1 flex gap-1">
          {message.agent_trace.map((t) => (
            <span key={t.agent} className="rounded bg-accent-soft px-1.5 py-0.5 text-[10px] normal-case text-accent">
              {t.title.replace(" Agent", "")}
            </span>
          ))}
        </span>
      </button>
      {open && (
        <div className="mt-2 space-y-2">
          {message.agent_trace.map((t) => (
            <div key={t.agent} className="rounded-lg bg-raised p-2.5">
              <p className="text-[11px] font-semibold text-accent">{t.title}</p>
              <p className="mt-1 whitespace-pre-wrap text-[11px] leading-relaxed text-ink-muted">{t.summary}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Bubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === "user";
  return (
    <div className={clsx("flex gap-3", isUser && "flex-row-reverse")}>
      <span
        className={clsx(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-full",
          isUser ? "bg-raised text-ink-secondary" : "bg-accent-soft text-accent",
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </span>
      <div
        className={clsx(
          "max-w-[85%] rounded-2xl px-4 py-3",
          isUser ? "bg-accent text-white" : "border border-edge bg-surface",
        )}
      >
        {isUser ? (
          <p className="text-sm leading-relaxed">{message.content}</p>
        ) : (
          <>
            <Markdown text={message.content} />
            <CitationList citations={message.citations} />
            <AgentTrace message={message} />
          </>
        )}
      </div>
    </div>
  );
}

export function ChatPanel({ patientId }: { patientId: string }) {
  const [session, setSession] = useState<ChatSession | null>(null);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadSessions = async () => {
    const list = await api<ChatSession[]>(`/patients/${patientId}/chat/sessions`);
    setSessions(list);
    return list;
  };

  useEffect(() => {
    loadSessions().then(async (list) => {
      const current = list[0] ?? (await api<ChatSession>(`/patients/${patientId}/chat/sessions`, { method: "POST" }));
      setSession(current);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [patientId]);

  useEffect(() => {
    if (!session) return;
    api<ChatMessage[]>(`/patients/${patientId}/chat/sessions/${session.id}/messages`).then(setMessages);
  }, [session, patientId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  const send = async (content: string) => {
    if (!session || !content.trim() || busy) return;
    setBusy(true);
    setDraft("");
    const optimistic: ChatMessage = {
      id: "tmp", role: "user", content, citations: [], agent_trace: [], created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimistic]);
    try {
      const pair = await api<ChatMessage[]>(
        `/patients/${patientId}/chat/sessions/${session.id}/messages`,
        { method: "POST", body: { content } },
      );
      setMessages((prev) => [...prev.filter((m) => m.id !== "tmp"), ...pair]);
      loadSessions();
    } catch (error) {
      setMessages((prev) => prev.filter((m) => m.id !== "tmp"));
      setDraft(content);
      alert(error instanceof Error ? error.message : "Failed to send");
    } finally {
      setBusy(false);
    }
  };

  const newSession = async () => {
    const created = await api<ChatSession>(`/patients/${patientId}/chat/sessions`, { method: "POST" });
    setSessions((prev) => [created, ...prev]);
    setSession(created);
    setMessages([]);
  };

  return (
    <div className="flex h-[calc(100vh-8rem)] gap-4">
      {/* Session list */}
      <aside className="hidden w-56 shrink-0 flex-col gap-1 lg:flex">
        <button
          onClick={newSession}
          className="mb-2 flex items-center gap-2 rounded-lg border border-edge px-3 py-2 text-[13px] font-semibold text-ink-secondary hover:bg-raised hover:text-ink"
        >
          <Plus className="h-4 w-4" /> New conversation
        </button>
        {sessions.map((s) => (
          <button
            key={s.id}
            onClick={() => setSession(s)}
            className={clsx(
              "truncate rounded-lg px-3 py-2 text-left text-[13px]",
              session?.id === s.id ? "bg-accent-soft text-accent" : "text-ink-secondary hover:bg-raised",
            )}
          >
            {s.title}
          </button>
        ))}
      </aside>

      {/* Thread */}
      <div className="flex min-w-0 flex-1 flex-col rounded-2xl border border-edge bg-bg">
        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {messages.length === 0 && !busy && (
            <div className="mx-auto max-w-md pt-16 text-center">
              <Bot className="mx-auto h-10 w-10 text-accent" />
              <h3 className="mt-3 text-lg font-semibold">Chat with this patient&apos;s health data</h3>
              <p className="mt-1 text-sm text-ink-muted">
                Answers are grounded in uploaded records and cited sources — never invented.
              </p>
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-full border border-edge px-3 py-1.5 text-xs text-ink-secondary hover:border-accent hover:text-accent"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) => (
            <Bubble key={m.id} message={m} />
          ))}
          {busy && (
            <div className="flex items-center gap-2 pl-11 text-sm text-ink-muted">
              <Loader2 className="h-4 w-4 animate-spin text-accent" />
              Agents are analyzing the records…
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(draft);
          }}
          className="flex items-center gap-2 border-t border-edge p-3"
        >
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            placeholder="Ask about labs, medications, history…"
            className="flex-1 rounded-xl border border-edge bg-raised px-4 py-2.5 text-sm placeholder:text-ink-muted focus:border-accent focus:outline-none"
          />
          <button
            type="submit"
            disabled={busy || !draft.trim()}
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent text-white transition-opacity disabled:opacity-40"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
