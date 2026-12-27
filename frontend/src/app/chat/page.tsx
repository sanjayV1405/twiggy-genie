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
  "Find vegetarian restaurants in Chennai",
  "Show me Jain options under ₹300",
  "What's in my cart?",
  "Preview my order",
];

function ChatContent() {
  const { token, profile } = useAuth();
  const { cart, refreshCart } = useCart();
  const searchParams = useSearchParams();
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hi! I'm Twiggy Genie. Tell me what you're craving, your budget, or any dietary rules—I'll search open kitchens through verified tools and never place an order without your explicit confirmation.",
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
            if (
              trace.tool_name === "add_to_cart" ||
              trace.tool_name === "place_order"
            ) {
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
      setError(
        err instanceof Error ? err.message : "Failed to reach Twiggy Genie."
      );
      setMessages((prev) =>
        prev.filter((m) => m.id !== asstId || m.content.length > 0)
      );
    } finally {
      setActiveTool(null);
      setStreaming(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-4 pt-2">
      {/* Assistant Header */}
      <GlassCard
        strong
        className="animate-rise-in flex flex-wrap items-center justify-between gap-3 px-5 py-3.5"
      >
        <div className="flex items-center gap-3.5">
          <div className="relative">
            <GenieMascotArt size="sm" thinking={streaming || Boolean(activeTool)} />
            <span
              className={`absolute bottom-0 right-0 h-3 w-3 rounded-full ring-2 ring-white ${
                token ? "bg-emerald-500" : "bg-amber-400"
              }`}
            />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-extrabold tracking-tight text-ink">
                Twiggy Genie
              </h1>
              <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700 ring-1 ring-emerald-200/80">
                MCP Active
              </span>
            </div>
            <p className="text-xs font-medium text-ink-muted">
              {profile
                ? `Protecting ${profile.diet} · ${profile.city}${
                    profile.allergens.length > 0
                      ? ` · No ${profile.allergens.join(", ")}`
                      : ""
                  }`
                : "Sign in to enable personalized safety & ordering"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Link
            href="/restaurants"
            className="rounded-full bg-white/80 px-3.5 py-1.5 text-xs font-semibold text-ink-muted ring-1 ring-black/[0.06] transition hover:bg-white hover:text-ink"
          >
            Explore
          </Link>
          <Link
            href="/cart"
            className="tabular-nums inline-flex items-center gap-1.5 rounded-full bg-ink px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-neutral-800"
          >
            <span>Cart</span>
            {cart.item_count > 0 && (
              <span className="accent-gradient rounded-full px-1.5 py-0.5 text-[10px] font-bold text-white">
                {cart.item_count} · ₹{cart.subtotal_inr}
              </span>
            )}
          </Link>
        </div>
      </GlassCard>

      {!token && (
        <GlassCard className="animate-rise-delay-1 flex flex-wrap items-center justify-between gap-3 px-5 py-4">
          <div>
            <p className="text-sm font-bold text-ink">Sign in to start chatting</p>
            <p className="text-xs text-ink-muted">
              Authentication protects your dietary rules, allergens, and active cart.
            </p>
          </div>
          <Link href="/profile">
            <GradientButton className="px-5 py-2.5 text-xs">
              Go to Profile →
            </GradientButton>
          </Link>
        </GlassCard>
      )}

      {error && <ErrorBanner message={error} />}

      {/* Conversation Stage */}
      <GlassCard className="flex min-h-[430px] max-h-[60vh] flex-col gap-5 overflow-y-auto p-5 sm:p-6">
        {messages.map((msg, idx) => {
          const isUser = msg.role === "user";
          const isActiveStream = streaming && idx === messages.length - 1 && !isUser;
          return (
            <div
              key={msg.id}
              className={`animate-rise-in flex gap-3 ${
                isUser ? "justify-end" : "justify-start"
              }`}
            >
              {!isUser && (
                <div className="mt-1 hidden sm:block">
                  <GenieMascotArt size="xs" thinking={isActiveStream} />
                </div>
              )}

              <div
                className={`flex max-w-[88%] flex-col sm:max-w-[78%] ${
                  isUser ? "items-end" : "items-start"
                }`}
              >
                {/* Truthful verified MCP tool trace pills */}
                {msg.traces && msg.traces.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {msg.traces.map((t) => (
                      <span
                        key={`${msg.id}-tr-${t.order}`}
                        className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-semibold backdrop-blur-sm ${
                          t.status === "completed"
                            ? "bg-emerald-50/90 text-emerald-800 ring-1 ring-emerald-200/80"
                            : "bg-amber-50/90 text-amber-900 ring-1 ring-amber-200/80"
                        }`}
                      >
                        <span
                          className={`inline-flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold ${
                            t.status === "completed"
                              ? "bg-emerald-200/80 text-emerald-900"
                              : "bg-amber-200/80 text-amber-900"
                          }`}
                        >
                          {t.status === "completed" ? "✓" : "!"}
                        </span>
                        {t.summary}
                      </span>
                    ))}
                  </div>
                )}

                <div
                  className={`whitespace-pre-wrap rounded-[22px] px-4 py-3 text-sm leading-relaxed ${
                    isUser
                      ? "rounded-br-md bg-ink text-white shadow-glass-hover"
                      : "rounded-bl-md bg-white/88 text-ink ring-1 ring-black/[0.05] shadow-sm"
                  }`}
                >
                  {msg.content ? (
                    <>
                      {msg.content}
                      {isActiveStream && (
                        <span className="ml-1 inline-block h-4 w-1.5 animate-pulse rounded-full bg-mint align-middle" />
                      )}
                    </>
                  ) : isActiveStream ? (
                    <span className="inline-flex items-center gap-2 text-ink-muted">
                      <span className="flex gap-1">
                        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-mint" />
                        <span
                          className="h-1.5 w-1.5 animate-bounce rounded-full bg-citrus"
                          style={{ animationDelay: "0.12s" }}
                        />
                        <span
                          className="h-1.5 w-1.5 animate-bounce rounded-full bg-coral"
                          style={{ animationDelay: "0.24s" }}
                        />
                      </span>
                      <span className="text-xs font-medium">Thinking…</span>
                    </span>
                  ) : (
                    ""
                  )}
                </div>
              </div>
            </div>
          );
        })}

        {/* Live MCP Tool Execution Indicator */}
        {activeTool && (
          <div className="animate-rise-in flex items-center gap-3 pl-0 sm:pl-11">
            <div className="thinking-shimmer inline-flex items-center gap-2.5 rounded-full px-4 py-2 text-xs font-semibold text-emerald-900 ring-1 ring-emerald-200/80 shadow-sm">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-600" />
              </span>
              {activeTool}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </GlassCard>

      {/* Suggestion Chips */}
      <div className="no-scrollbar flex gap-2 overflow-x-auto pb-0.5">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            disabled={streaming || !token}
            onClick={() => void sendMessage(s)}
            className="liquid-pill ease-spring shrink-0 rounded-full px-4 py-2 text-xs font-semibold text-graphite-muted transition-all duration-200 hover:-translate-y-0.5 hover:bg-white hover:text-graphite disabled:cursor-not-allowed disabled:opacity-75"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Floating Glass Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void sendMessage(input);
        }}
        className="liquid-glass-strong flex items-center gap-2 rounded-full p-2 pl-5 transition-all focus-within:ring-2 focus-within:ring-coral/35"
      >
        <input
          id="genie-message"
          name="message"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Genie for restaurants, menus, dietary checks, or cart help…"
          disabled={streaming}
          className="w-full min-w-0 bg-transparent text-sm font-medium text-ink placeholder:text-ink-muted/60 focus:outline-none"
          aria-label="Message Twiggy Genie"
        />
        <GradientButton
          type="submit"
          disabled={streaming || !input.trim() || !token}
          className="shrink-0 px-5 py-2.5 text-xs sm:text-sm"
        >
          {streaming ? "Thinking…" : "Send ↑"}
        </GradientButton>
      </form>

      <p className="text-center text-[11px] font-medium text-ink-muted/80">
        Live status pills reflect verified ordering tool checks. Orders are never placed automatically.
      </p>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense
      fallback={
        <div className="p-10 text-center text-sm font-medium text-ink-muted">
          Warming up Twiggy Genie…
        </div>
      }
    >
      <ChatContent />
    </Suspense>
  );
}
