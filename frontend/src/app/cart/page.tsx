"use client";

import Link from "next/link";
import { useState } from "react";
import {
  DietBadge,
  ErrorBanner,
  GlassCard,
  GradientButton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";

export default function CartPage() {
  const { token } = useAuth();
  const { cart, busy, updateQty, removeItem } = useCart();
  const [error, setError] = useState<string | null>(null);

  async function onQtyChange(dishId: string, nextQty: number) {
    setError(null);
    try {
      if (nextQty <= 0) {
        await removeItem(dishId);
      } else {
        await updateQty(dishId, nextQty);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not update cart.");
    }
  }

  if (!token) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-ink">Your Cart</h1>
        <p className="mt-2 text-sm text-ink-muted">
          Sign in on your Profile page to view and manage your cart.
        </p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Go to Profile →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (cart.items.length === 0) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-ink">Your cart is empty</h1>
        <p className="mt-2 text-sm text-ink-muted">
          Discover restaurants or ask Twiggy Genie for recommendations.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link href="/restaurants">
            <GradientButton>Explore Restaurants</GradientButton>
          </Link>
          <Link
            href="/chat"
            className="liquid-glass rounded-full px-5 py-3 text-sm font-semibold text-ink hover:bg-white/90"
          >
            Ask Genie
          </Link>
        </div>
      </GlassCard>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tight text-ink">Your Cart</h1>
        <p className="mt-1 text-sm text-ink-muted">
          {cart.restaurant_name ?? cart.restaurant_id} · {cart.item_count} item(s)
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      <GlassCard strong className="divide-y divide-slate-200/60 overflow-hidden">
        {cart.items.map((item) => (
          <div
            key={item.dish_id}
            className="flex items-center justify-between gap-4 p-5"
          >
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <DietBadge vegType={item.veg_type} jainFriendly={item.jain_friendly} />
                <span className="text-[11px] font-medium text-ink-muted">
                  {item.dish_id}
                </span>
              </div>
              <h2 className="text-sm font-bold text-ink">{item.name}</h2>
              <p className="text-xs text-ink-muted">
                ₹{item.unit_price_inr} each · Line total{" "}
                <strong className="text-ink">₹{item.line_total_inr}</strong>
              </p>
            </div>

            <div className="flex items-center gap-2">
              <div className="flex items-center rounded-full bg-white/90 ring-1 ring-slate-200/80">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void onQtyChange(item.dish_id, item.quantity - 1)}
                  aria-label={`Decrease quantity of ${item.name}`}
                  className="px-3 py-1.5 text-sm font-bold text-ink hover:text-indigo-700 disabled:opacity-40"
                >
                  −
                </button>
                <span className="min-w-6 text-center text-sm font-semibold text-ink">
                  {item.quantity}
                </span>
                <button
                  type="button"
                  disabled={busy || item.quantity >= 50}
                  onClick={() => void onQtyChange(item.dish_id, item.quantity + 1)}
                  aria-label={`Increase quantity of ${item.name}`}
                  className="px-3 py-1.5 text-sm font-bold text-ink hover:text-indigo-700 disabled:opacity-40"
                >
                  +
                </button>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void onQtyChange(item.dish_id, 0)}
                aria-label={`Remove ${item.name}`}
                className="rounded-full px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50 disabled:opacity-40"
              >
                Remove
              </button>
            </div>
          </div>
        ))}
      </GlassCard>

      <GlassCard className="space-y-3 p-5">
        <div className="flex items-center justify-between text-sm text-ink-muted">
          <span>Item Subtotal (server-calculated)</span>
          <span className="font-semibold text-ink">₹{cart.subtotal_inr}</span>
        </div>
        <div className="flex items-center justify-between border-t border-slate-200/60 pt-3 text-base font-extrabold text-ink">
          <span>Total</span>
          <span className="accent-text">₹{cart.subtotal_inr}</span>
        </div>
        {cart.subtotal_inr > 2000 && (
          <p className="rounded-2xl bg-indigo-50 px-3.5 py-2 text-xs font-medium text-indigo-800">
            Orders strictly above ₹2,000 require two separate explicit confirmation steps at checkout.
          </p>
        )}
      </GlassCard>

      <div className="rounded-2xl border border-amber-200/80 bg-amber-50/85 px-4 py-3 text-xs text-amber-900">
        <strong>Safe &amp; Secure Ordering:</strong> Previewing your order never places it automatically. Complete ingredient and cross-contamination data are unavailable in the catalog.
      </div>

      <Link href="/checkout" className="block">
        <GradientButton className="w-full py-3.5 text-base">
          Preview Order →
        </GradientButton>
      </Link>
    </div>
  );
}
