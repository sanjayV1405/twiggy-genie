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
        "Hi! I'm Genie. Tell me what you feel like eating, your budget, or any dietary needs—I'll help you find great options and never place an order until you confirm.",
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
      setError("Please sign in on your Profile page to chat with Genie.");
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
            setActiveTool(FRIENDLY_TOOL_LABELS[t.tool_name] ?? "Working on your request…");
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
        err instanceof Error
          ? err.message
          : "Sorry, Genie couldn't respond right now. Please try again."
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
      <GlassCard
        strong
        className="animate-rise-in flex flex-wrap items-center justify-between gap-3 px-5 py-3.5"
      >
        <div className="flex items-center gap-3.5">
          <div className="relative">
            <GenieMascotArt size="sm" thinking={streaming || Boolean(activeTool)} />
            <span
              className={`absolute bottom-0 right-0 h-3 w-3 rounded-full ring-2 ring-white ${
                token ? "bg-success" : "bg-amber-400"
              }`}
            />
          </div>
          <div>
            <h1 className="text-base font-extrabold tracking-tight text-graphite">
              Genie
            </h1>
            <p className="text-xs font-medium text-graphite-muted">
              {profile
                ? `Saved: ${profile.diet} · ${profile.city}${
                    profile.allergens.length > 0
                      ? ` · No ${profile.allergens.join(", ")}`
                      : ""
                  }`
                : "Your personal food assistant"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Link
            href="/restaurants"
            className="btn-blush rounded-full px-3.5 py-1.5 text-xs font-semibold"
          >
            Browse menus
          </Link>
          <Link
            href="/cart"
            className="tabular-nums inline-flex items-center gap-1.5 rounded-full border border-line bg-white px-4 py-1.5 text-xs font-bold text-graphite transition hover:bg-pearl"
          >
            <span>Cart</span>
            {cart.item_count > 0 && (
              <span className="rounded-full bg-brand px-1.5 py-0.5 text-[10px] font-bold text-white">
                {cart.item_count} · ₹{cart.subtotal_inr}
              </span>
            )}
          </Link>
        </div>
      </GlassCard>

      {!token && (
        <GlassCard className="animate-rise-delay-1 flex flex-wrap items-center justify-between gap-3 px-5 py-4">
          <div>
            <p className="text-sm font-bold text-graphite">Sign in to start chatting</p>
            <p className="text-xs text-graphite-muted">
              We&apos;ll remember your dietary preferences and keep your cart saved.
            </p>
          </div>
          <Link href="/profile">
            <GradientButton className="px-5 py-2.5 text-xs">
              Sign in →
            </GradientButton>
          </Link>
        </GlassCard>
      )}

      {error && <ErrorBanner message={error} />}

      <GlassCard className="flex min-h-[420px] max-h-[60vh] flex-col gap-5 overflow-y-auto p-5 sm:p-6">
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
                {msg.traces && msg.traces.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {msg.traces.map((t) => (
                      <span
                        key={`${msg.id}-tr-${t.order}`}
                        className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-semibold ${
                          t.status === "completed"
                            ? "border border-success/25 bg-emerald-50 text-success"
                            : "border border-brand/25 bg-blush text-brand-deep"
                        }`}
                      >
                        <span className="font-bold">
                          {t.status === "completed" ? "✓" : "!"}
                        </span>
                        {t.summary}
                      </span>
                    ))}
                  </div>
                )}

                <div
                  className={`whitespace-pre-wrap rounded-[20px] px-4 py-3 text-sm leading-relaxed ${
                    isUser
                      ? "rounded-br-md bg-brand text-white shadow-accent"
                      : "rounded-bl-md border border-line bg-pearl text-graphite"
                  }`}
                >
                  {msg.content ? (
                    <>
                      {msg.content}
                      {isActiveStream && (
                        <span className="ml-1 inline-block h-4 w-1.5 animate-pulse rounded-full bg-brand align-middle" />
                      )}
                    </>
                  ) : isActiveStream ? (
                    <span className="inline-flex items-center gap-2 text-graphite-muted">
                      <span className="flex gap-1">
                        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand" />
                        <span
                          className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand/70"
                          style={{ animationDelay: "0.12s" }}
                        />
                        <span
                          className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand/40"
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

        {activeTool && (
          <div className="animate-rise-in flex items-center gap-3 pl-0 sm:pl-11">
            <div className="thinking-shimmer inline-flex items-center gap-2.5 rounded-full border border-line px-4 py-2 text-xs font-semibold text-graphite">
              <span className="relative flex h-2.5 w-2.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-brand/60" />
                <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-brand" />
              </span>
              {activeTool}
            </div>
          </div>
        )}
        <div ref={endRef} />
      </GlassCard>

      <div className="no-scrollbar flex gap-2 overflow-x-auto pb-0.5">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            disabled={streaming || !token}
            onClick={() => void sendMessage(s)}
            className="liquid-pill ease-spring shrink-0 rounded-full px-4 py-2 text-xs font-semibold text-graphite transition hover:bg-blush hover:text-brand-deep disabled:cursor-not-allowed disabled:opacity-70"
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
        className="glass-chrome flex items-center gap-2 rounded-full p-2 pl-5 focus-within:ring-2 focus-within:ring-brand/30"
      >
        <input
          id="genie-message"
          name="message"
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask for restaurants, dishes, or cart help…"
          disabled={streaming}
          className="w-full min-w-0 bg-transparent text-sm font-medium text-graphite placeholder:text-graphite-muted/75 focus:outline-none"
          aria-label="Message Genie"
        />
        <GradientButton
          type="submit"
          disabled={streaming || !input.trim() || !token}
          className="shrink-0 px-5 py-2.5 text-xs sm:text-sm"
        >
          {streaming ? "Thinking…" : "Send ↑"}
        </GradientButton>
      </form>

      <p className="text-center text-[11px] font-medium text-graphite-muted">
        Orders are never placed until you review and explicitly confirm.
      </p>
    </div>
  );
}

export default function ChatPage() {
  return (
    <Suspense
      fallback={
        <div className="p-10 text-center text-sm font-medium text-graphite-muted">
          Loading Genie…
        </div>
      }
    >
      <ChatContent />
    </Suspense>
  );
}
