"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { OfflineStateCard } from "@/components/ui/LiquidGlass";
import {
  GlassCard,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { cancelOrder, fetchOrderDetail } from "@/lib/api";
import type { OrderResponse, OrderStatus } from "@/lib/types";

const LIFECYCLE_STEPS: { key: OrderStatus; label: string }[] = [
  { key: "placed", label: "Placed" },
  { key: "accepted", label: "Accepted" },
  { key: "preparing", label: "Preparing" },
  { key: "out_for_delivery", label: "On the way" },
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
      setError(err instanceof Error ? err.message : "Could not load this order.");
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
        <h1 className="text-2xl font-extrabold text-graphite">Order details</h1>
        <p className="mt-2 text-sm text-graphite-muted">Sign in to view your order status.</p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Sign in →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (loading) return <LoadingSkeleton className="mx-auto h-96 max-w-2xl" />;
  if (error || !order) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <Link href="/orders" className="liquid-pill inline-flex rounded-full px-4 py-1.5 text-xs font-semibold text-graphite-muted">
          ← Back to Orders
        </Link>
        <OfflineStateCard
          title="Couldn't load this order"
          message={error ?? "We couldn't find that order right now."}
          onRetry={() => void loadOrder()}
        />
      </div>
    );
  }

  const activeIdx = LIFECYCLE_STEPS.findIndex((s) => s.key === order.status);
  const isCancelled = order.status === "cancelled";
  const canCancel = order.status === "placed" || order.status === "accepted";

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="animate-rise-in flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link href="/orders" className="text-xs font-semibold text-brand hover:underline">
            ← All orders
          </Link>
          <h1 className="mt-1 text-3xl font-extrabold tracking-[-0.03em] text-graphite">
            Order status
          </h1>
          <p className="mt-0.5 tabular-nums text-xs text-graphite-muted">
            Order #{order.id.slice(0, 8).toUpperCase()}
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadOrder()}
          className="liquid-pill rounded-full px-4 py-2 text-xs font-bold text-graphite hover:bg-pearl"
        >
          Refresh
        </button>
      </div>

      <GlassCard strong className="animate-rise-delay-1 space-y-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-graphite-muted">
              Current status
            </p>
            <h2 className="mt-0.5 text-2xl font-extrabold capitalize text-graphite">
              {order.status.replaceAll("_", " ")}
            </h2>
          </div>
          {order.estimated_eta_minutes !== null && !isCancelled && (
            <div className="rounded-2xl border border-success/25 bg-emerald-50 px-4 py-2.5 text-right">
              <p className="text-[11px] font-semibold text-success">
                Estimated arrival
              </p>
              <p className="tabular-nums text-xl font-extrabold text-graphite">
                ~{order.estimated_eta_minutes} min
              </p>
            </div>
          )}
        </div>

        {isCancelled ? (
          <div className="rounded-2xl border border-brand/25 bg-blush p-4 text-sm font-semibold text-brand-deep">
            This order has been cancelled.
          </div>
        ) : (
          <ol className="grid grid-cols-5 gap-2">
            {LIFECYCLE_STEPS.map((step, idx) => {
              const done = idx <= activeIdx;
              const isCurrent = idx === activeIdx;
              return (
                <li key={step.key} className="flex flex-col items-center text-center">
                  <span
                    className={`flex h-9 w-9 items-center justify-center rounded-full text-xs font-bold transition-all sm:h-10 sm:w-10 ${
                      isCurrent
                        ? "bg-brand text-white shadow-accent scale-105"
                        : done
                          ? "bg-success text-white"
                          : "bg-pearl text-graphite-muted ring-1 ring-line"
                    }`}
                  >
                    {done ? "✓" : idx + 1}
                  </span>
                  <span
                    className={`mt-2 text-[10px] font-semibold sm:text-[11px] ${
                      done ? "text-graphite" : "text-graphite-muted"
                    }`}
                  >
                    {step.label}
                  </span>
                </li>
              );
            })}
          </ol>
        )}

        <p className="rounded-xl bg-pearl px-4 py-3 text-xs leading-relaxed text-graphite-muted">
          Delivering to: <strong className="text-graphite">{order.delivery_address}</strong>
          {order.eta_is_estimated && " · Arrival time is an estimate."}
        </p>
      </GlassCard>

      <GlassCard className="space-y-3 p-6">
        <h3 className="text-xs font-bold uppercase tracking-wider text-graphite-muted">
          Items ordered
        </h3>
        <ul className="divide-y divide-line text-sm">
          {order.items.map((it) => (
            <li key={it.dish_id} className="flex justify-between py-2.5">
              <span className="font-medium text-graphite">
                <span className="tabular-nums mr-1.5 font-bold text-graphite-muted">
                  {it.quantity}×
                </span>
                {it.dish_name_snapshot}
              </span>
              <span className="tabular-nums font-bold text-graphite">
                ₹{it.line_total_inr}
              </span>
            </li>
          ))}
        </ul>
        <div className="flex justify-between border-t border-line pt-3 text-base font-extrabold text-graphite">
          <span>Total</span>
          <span className="tabular-nums text-brand">₹{order.total_inr}</span>
        </div>
      </GlassCard>

      {canCancel && (
        <button
          type="button"
          disabled={cancelling}
          onClick={() => void handleCancel()}
          className="btn-blush w-full rounded-full py-3 text-sm font-semibold disabled:opacity-50"
        >
          {cancelling ? "Cancelling…" : "Cancel order"}
        </button>
      )}
    </div>
  );
}
