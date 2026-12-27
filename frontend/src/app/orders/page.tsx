"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { FoodImage } from "@/components/ui/FoodImage";
import { OfflineStateCard } from "@/components/ui/LiquidGlass";
import {
  GlassCard,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { fetchOrders } from "@/lib/api";
import { getDishImage } from "@/lib/images";
import type { OrderResponse } from "@/lib/types";

export default function OrdersListPage() {
  const { token } = useAuth();
  const [orders, setOrders] = useState<OrderResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(false);
    fetchOrders(token)
      .then((res) => {
        if (active) setOrders(res.items);
      })
      .catch(() => {
        if (active) setError(true);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, retryKey]);

  if (!token) {
    return (
      <GlassCard strong className="animate-rise-in mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-graphite">
          Your orders
        </h1>
        <p className="mt-2 text-sm text-graphite-muted">
          Sign in to view your current and past orders.
        </p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Sign in →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-3xl space-y-4">
        <LoadingSkeleton className="h-24" />
        <LoadingSkeleton className="h-24" />
        <LoadingSkeleton className="h-24" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto max-w-2xl">
        <OfflineStateCard
          title="Couldn't load your orders"
          message="Please try again in a moment."
          onRetry={() => setRetryKey((k) => k + 1)}
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="animate-rise-in">
        <h1 className="text-3xl font-extrabold tracking-[-0.03em] text-graphite">
          Your orders
        </h1>
        <p className="mt-1 text-sm text-graphite-muted">
          Track active deliveries and review past meals.
        </p>
      </div>

      {orders.length === 0 ? (
        <GlassCard className="p-10 text-center">
          <p className="text-base font-bold text-graphite">No orders yet</p>
          <p className="mt-1 text-sm text-graphite-muted">
            When you place an order, it will appear right here.
          </p>
          <Link href="/restaurants" className="mt-5 inline-block">
            <GradientButton>Explore restaurants</GradientButton>
          </Link>
        </GlassCard>
      ) : (
        <div className="space-y-4">
          {orders.map((order) => {
            const firstItem = order.items[0];
            const isCancelled = order.status === "cancelled";
            const isDelivered = order.status === "delivered";
            return (
              <Link
                key={order.id}
                href={`/orders/${order.id}`}
                className="group block"
              >
                <article className="surface-card flex flex-wrap items-center gap-4 rounded-[18px] p-4 transition-[transform,box-shadow] duration-200 hover:-translate-y-0.5 hover:shadow-glass-hover sm:p-5">
                  <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl sm:h-20 sm:w-20">
                    <FoodImage
                      src={getDishImage(
                        firstItem?.dish_name_snapshot,
                        null,
                        firstItem?.dish_id
                      )}
                      alt={firstItem?.dish_name_snapshot ?? "Ordered food"}
                      className="h-full w-full"
                      sizes="80px"
                    />
                  </div>

                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold capitalize ${
                          isCancelled
                            ? "bg-blush text-brand-deep"
                            : isDelivered
                              ? "bg-emerald-50 text-success"
                              : "bg-pearl text-graphite ring-1 ring-line"
                        }`}
                      >
                        {order.status.replaceAll("_", " ")}
                      </span>
                      <span className="tabular-nums text-[11px] font-medium text-graphite-muted">
                        #{order.id.slice(0, 8).toUpperCase()}
                      </span>
                    </div>
                    <h2 className="truncate text-sm font-bold text-graphite group-hover:text-brand sm:text-base">
                      {order.items
                        .map((i) => `${i.quantity}× ${i.dish_name_snapshot}`)
                        .join(", ")}
                    </h2>
                    <p className="tabular-nums text-xs text-graphite-muted">
                      {new Date(order.placed_at).toLocaleDateString()} ·{" "}
                      <strong className="text-graphite">₹{order.total_inr}</strong>
                    </p>
                  </div>

                  <span className="shrink-0 text-xs font-bold text-brand">
                    {isDelivered || isCancelled ? "Details →" : "Track →"}
                  </span>
                </article>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
