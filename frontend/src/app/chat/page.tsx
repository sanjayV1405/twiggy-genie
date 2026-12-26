"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { ErrorBanner, GlassCard, GradientButton } from "@/components/ui/Primitives";
import { GenieMascotArt } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { FRIENDLY_TOOL_LABELS } from "@/lib/images";
import { streamGenieChat } from "@/lib/sse";
import type { ToolTraceItem } from "@/lib/types";

interface ChatMsg {
  id: string;
  role: "user" | "assistant";
  content: string;
  traces?: ToolTraceItem[];
  provider?: string;
}

const SUGGESTIONS = [
  "Find vegetarian restaurants in Bengaluru",
  "Show me Jain options under ₹300",
  "What's in my cart?",
  "Preview my order",
];

function ChatContent() {
  const { token, profile } = useAuth();
  const { refreshCart } = useCart();
  const searchParams = useSearchParams();
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hi! I'm Twiggy Genie. Tell me what you're craving, your budget, or any dietary preferences, and I'll find safe options for you.",
    },
  ]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [activeTool, setActiveTool] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const prefilled = useRef(false);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, activeTool, streaming]);

  useEffect(() => {
    const q = searchParams.get("q");
    if (q && !prefilled.current) {
      prefilled.current = true;
      setInput(q);
    }
  }, [searchParams]);

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || streaming) return;
    if (!token) {
      setError("Please sign in on the Profile page to chat with Twiggy Genie.");
      return;
    }

    setError(null);
    setInput("");
    const userMsg: ChatMsg = {
      id: `u-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    const asstId = `a-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: asstId, role: "assistant", content: "", traces: [] },
    ]);
    setStreaming(true);
    setActiveTool(null);

    try {
      await streamGenieChat(
        token,
        { message: trimmed, conversation_id: conversationId },
        {
          onToolStarted: (t) => {
            setActiveTool(FRIENDLY_TOOL_LABELS[t.tool_name] ?? `Running ${t.tool_name}…`);
          },
          onToolCompleted: (trace) => {
            setActiveTool(null);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? { ...m, traces: [...(m.traces ?? []), trace] }
                  : m
              )
            );
            if (trace.tool_name === "add_to_cart" || trace.tool_name === "place_order") {
              void refreshCart();
            }
          },
          onToolFailed: (trace) => {
            setActiveTool(null);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? { ...m, traces: [...(m.traces ?? []), trace] }
                  : m
              )
            );
          },
          onChunk: (chunkText) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId ? { ...m, content: m.content + chunkText } : m
              )
            );
          },
          onFinal: (payload) => {
            setConversationId(payload.conversation_id);
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? {
                      ...m,
                      content: payload.response,
                      traces: payload.tool_traces,
                      provider: payload.provider_used,
                    }
                  : m
              )
            );
          },
        }
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to reach Twiggy Genie.");
      setMessages((prev) => prev.filter((m) => m.id !== asstId || m.content.length > 0));
    } finally {
      setActiveTool(null);
      setStreaming(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-4">
      <GlassCard strong className="flex items-center justify-between px-5 py-3.5">
        <div className="flex items-center gap-3">
          <GenieMascotArt size="sm" />
          <div>
            <h1 className="text-sm font-bold text-ink">Twiggy Genie</h1>
            <p className="flex items-center gap-1.5 text-xs text-ink-muted">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              {profile
                ? `Online · ${profile.diet} · ${profile.city}`
                : "Sign in to start ordering"}
            </p>
          </div>
        </div>
        <Link
          href="/cart"
          className="rounded-full bg-white/80 px-3.5 py-1.5 text-xs font-semibold text-ink ring-1 ring-indigo-100 hover:bg-white"
        >
          View Cart →
        </Link>
      </GlassCard>

      {!token && (
        <GlassCard className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
          <p className="text-sm text-ink-muted">
            Sign in or register so Genie can protect your diet, allergies, and cart.
          </p>
          <Link href="/profile">
            <GradientButton className="px-4 py-2 text-xs">
              Go to Profile →
            </GradientButton>
          </Link>
        </GlassCard>
      )}

      {error && <ErrorBanner message={error} />}

      <GlassCard className="flex min-h-[420px] max-h-[60vh] flex-col gap-4 overflow-y-auto p-5">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex flex-col ${
              msg.role === "user" ? "items-end" : "items-start"
            }`}
          >
            {msg.traces && msg.traces.length > 0 && (
              <div className="mb-2 flex flex-wrap gap-1.5">
                {msg.traces.map((t) => (
                  <span
                    key={`${msg.id}-tr-${t.order}`}
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-medium ${
                      t.status === "completed"
                        ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200/70"
                        : "bg-amber-50 text-amber-800 ring-1 ring-amber-200/70"
                    }`}
                  >
                    {t.status === "completed" ? "✓" : "!"} {t.summary}
                  </span>
                ))}
              </div>
            )}

            <div
              className={`max-w-[85%] whitespace-pre-wrap rounded-3xl px-4 py-3 text-sm leading-relaxed ${
                msg.role === "user"
                  ? "accent-gradient text-white shadow-accent"
                  : "bg-white/85 text-ink ring-1 ring-white/80"
              }`}
            >
              {msg.content || (streaming ? "Thinking…" : "")}
            </div>
          </div>
        ))}

        {activeTool && (
          <div className="inline-flex w-fit items-center gap-2 rounded-full bg-indigo-50 px-3.5 py-1.5 text-xs font-medium text-indigo-700 ring-1 ring-indigo-200/70">
            <span className="h-2 w-2 animate-bounce rounded-full bg-indigo-500" />
            {activeTool}
          </div>
        )}
        <div ref={endRef} />
      </GlassCard>

      <div className="no-scrollbar flex gap-2 overflow-x-auto pb-1">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            disabled={streaming || !token}
            onClick={() => void sendMessage(s)}
            className="shrink-0 rounded-full bg-white/75 px-3.5 py-1.5 text-xs font-medium text-ink-muted ring-1 ring-white/80 backdrop-blur-md transition hover:bg-white hover:text-indigo-700 disabled:opacity-50"
          >
            {s}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage(input);
        }}
        className="liquid-glass-strong flex items-center gap-2 rounded-full p-2 pl-5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Genie for restaurants, menus, or cart help…"
          disabled={streaming}
          className="w-full bg-transparent text-sm text-ink placeholder:text-slate-400 focus:outline-none"
          aria-label="Message Twiggy Genie"
        />
        <GradientButton
          type="submit"
          disabled={streaming || !input.trim() || !token}
          className="shrink-0 px-5 py-2.5 text-xs"
        >
          {streaming ? "Sending…" : "Send ↑"}
        </GradientButton>
      </form>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-sm text-ink-muted">Loading Genie…</div>}>
      <ChatContent />
    </Suspense>
  );
}
