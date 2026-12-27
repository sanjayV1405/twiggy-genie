"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  ErrorBanner,
  GlassCard,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { cancelOrder, fetchOrderDetail } from "@/lib/api";
import type { OrderResponse, OrderStatus } from "@/lib/types";

const LIFECYCLE_STEPS: { key: OrderStatus; label: string }[] = [
  { key: "placed", label: "Ordered" },
  { key: "accepted", label: "Accepted" },
  { key: "preparing", label: "Preparing" },
  { key: "out_for_delivery", label: "On the Way" },
  { key: "delivered", label: "Delivered" },
];

export default function OrderTrackingPage() {
  const params = useParams<{ id: string }>();
  const orderId = params.id;
  const { token } = useAuth();

  const [order, setOrder] = useState<OrderResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [cancelling, setCancelling] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadOrder = useCallback(async () => {
    if (!token) return;
    try {
      const data = await fetchOrderDetail(token, orderId);
      setOrder(data);
      setError(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not load order.");
    } finally {
      setLoading(false);
    }
  }, [token, orderId]);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    void loadOrder();
    const interval = setInterval(() => {
      void loadOrder();
    }, 10000);
    return () => clearInterval(interval);
  }, [token, loadOrder]);

  async function handleCancel() {
    if (!token || !order) return;
    setCancelling(true);
    setError(null);
    try {
      const updated = await cancelOrder(token, order.id, "Cancelled by user");
      setOrder(updated);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Order could not be cancelled.");
    } finally {
      setCancelling(false);
    }
  }

  if (!token) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-ink">Track Order</h1>
        <p className="mt-2 text-sm text-ink-muted">Sign in to view your order status.</p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Go to Profile →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (loading) return <LoadingSkeleton className="mx-auto h-96 max-w-2xl" />;
  if (error || !order) return <ErrorBanner message={error ?? "Order not found."} />;

  const activeIdx = LIFECYCLE_STEPS.findIndex((s) => s.key === order.status);
  const isCancelled = order.status === "cancelled";
  const canCancel = order.status === "placed" || order.status === "accepted";

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="animate-rise-in flex items-center justify-between gap-3">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-mint">
            Live Status
          </p>
          <h1 className="mt-1 text-3xl font-extrabold tracking-[-0.03em] text-ink">
            Track Order
          </h1>
          <p className="mt-1 font-mono text-xs text-ink-muted">
            Order #{order.id.slice(0, 8).toUpperCase()}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadOrder()}
          className="liquid-pill rounded-full px-4 py-2 text-xs font-bold text-ink transition hover:bg-white"
        >
          Refresh
        </button>
      </div>

      <GlassCard strong className="animate-rise-delay-1 space-y-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-ink-muted">
              Current State
            </p>
            <h2 className="mt-0.5 text-2xl font-extrabold capitalize text-ink">
              {order.status.replaceAll("_", " ")}
            </h2>
          </div>
          {order.estimated_eta_minutes !== null && !isCancelled && (
            <div className="rounded-2xl bg-emerald-50/90 px-4 py-2.5 text-right ring-1 ring-emerald-200/80">
              <p className="text-[11px] font-semibold text-emerald-700">
                ETA {order.eta_is_estimated ? "(est.)" : ""}
              </p>
              <p className="tabular-nums text-xl font-extrabold text-emerald-950">
                ~{order.estimated_eta_minutes} min
              </p>
            </div>
          )}
        </div>

        {isCancelled ? (
          <div className="rounded-2xl bg-rose-50 p-4 text-sm font-semibold text-rose-800 ring-1 ring-rose-200">
            This order was cancelled.
          </div>
        ) : (
          <ol className="grid grid-cols-5 gap-2">
            {LIFECYCLE_STEPS.map((step, idx) => {
              const done = idx <= activeIdx;
              const isCurrent = idx === activeIdx;
              return (
                <li key={step.key} className="flex flex-col items-center text-center">
                  <span
                    className={`flex h-10 w-10 items-center justify-center rounded-full text-xs font-bold transition-all ${
                      isCurrent
                        ? "accent-gradient text-white shadow-accent scale-110"
                        : done
                          ? "accent-mint text-white shadow-mint"
                          : "bg-black/[0.05] text-ink-muted/60"
                    }`}
                  >
                    {done ? "✓" : idx + 1}
                  </span>
                  <span
                    className={`mt-2 text-[11px] font-semibold ${
                      done ? "text-ink" : "text-ink-muted/60"
                    }`}
                  >
                    {step.label}
                  </span>
                </li>
              );
            })}
          </ol>
        )}

        <p className="rounded-2xl bg-black/[0.025] px-4 py-3 text-xs leading-relaxed text-ink-muted">
          Status updates are read directly from PostgreSQL (no simulated GPS progress).
          Delivering to: <strong className="text-ink">{order.delivery_address}</strong>
        </p>
      </GlassCard>

      <GlassCard className="space-y-3 p-6">
        <h3 className="text-xs font-bold uppercase tracking-[0.14em] text-ink-muted">
          Items
        </h3>
        <ul className="divide-y divide-black/[0.06] text-sm">
          {order.items.map((it) => (
            <li key={it.dish_id} className="flex justify-between py-2.5">
              <span className="font-medium text-ink">
                <span className="tabular-nums mr-1.5 font-bold text-ink-muted">
                  {it.quantity}×
                </span>
                {it.dish_name_snapshot}
              </span>
              <span className="tabular-nums font-bold text-ink">
                ₹{it.line_total_inr}
              </span>
            </li>
          ))}
        </ul>
        <div className="flex justify-between border-t border-black/[0.06] pt-3 text-base font-extrabold text-ink">
          <span>Total</span>
          <span className="tabular-nums accent-text">₹{order.total_inr}</span>
        </div>
      </GlassCard>

      {order.events.length > 0 && (
        <GlassCard className="space-y-2.5 p-6">
          <h3 className="text-xs font-bold uppercase tracking-[0.14em] text-ink-muted">
            Timeline Log
          </h3>
          <ul className="space-y-2 text-xs text-ink-muted">
            {order.events.map((ev, i) => (
              <li key={`${ev.event_type}-${i}`} className="flex justify-between gap-2">
                <span className="font-semibold capitalize text-ink">
                  {ev.event_type.replaceAll("_", " ")}
                </span>
                <span className="tabular-nums">
                  {new Date(ev.created_at).toLocaleString()}
                </span>
              </li>
            ))}
          </ul>
        </GlassCard>
      )}

      {canCancel && (
        <button
          type="button"
          disabled={cancelling}
          onClick={() => void handleCancel()}
          className="w-full rounded-full border border-rose-200 bg-rose-50/90 px-5 py-3 text-sm font-semibold text-rose-700 transition hover:bg-rose-100 disabled:opacity-50"
        >
          {cancelling ? "Cancelling…" : "Cancel Order"}
        </button>
      )}
    </div>
  );
}
