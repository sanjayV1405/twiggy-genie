"use client";

import Link from "next/link";
import { useState } from "react";
import { FoodImage } from "@/components/ui/FoodImage";
import {
  DietBadge,
  ErrorBanner,
  GlassCard,
  GradientButton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { getDishImage } from "@/lib/images";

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
      <GlassCard strong className="animate-rise-in mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-graphite">
          Sign in to view your cart
        </h1>
        <p className="mt-2 text-sm text-graphite-muted">
          Your cart is bound strictly to your authenticated session and dietary profile.
        </p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Go to Profile →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (cart.items.length === 0) {
    return (
      <GlassCard strong className="animate-rise-in mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold tracking-tight text-graphite">
          Your cart is empty
        </h1>
        <p className="mt-2 text-sm text-graphite-muted">
          Explore open kitchens or ask Twiggy Genie to help pick your meal.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link href="/restaurants">
            <GradientButton>Explore Restaurants</GradientButton>
          </Link>
          <Link
            href="/chat"
            className="liquid-pill rounded-full px-5 py-3 text-sm font-semibold text-graphite transition hover:bg-neutral-50"
          >
            Ask Genie
          </Link>
        </div>
      </GlassCard>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="animate-rise-in flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold tracking-[-0.03em] text-graphite">
            Your Cart
          </h1>
          <p className="mt-1 text-sm text-graphite-muted">
            {cart.restaurant_name ?? cart.restaurant_id} · {cart.item_count} item(s)
          </p>
        </div>
        {cart.restaurant_id && (
          <Link
            href={`/restaurants/${cart.restaurant_id}`}
            className="liquid-pill rounded-full px-4 py-1.5 text-xs font-bold text-[#EE4D2D] hover:bg-orange-50"
          >
            + Add more dishes
          </Link>
        )}
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid gap-5 md:grid-cols-[1.35fr_0.9fr]">
        <GlassCard className="divide-y divide-black/[0.06] overflow-hidden">
          {cart.items.map((item) => (
            <div
              key={item.dish_id}
              className="flex items-center gap-4 p-4 sm:p-5"
            >
              <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl sm:h-20 sm:w-20">
                <FoodImage
                  src={getDishImage(item.name, null, item.dish_id)}
                  alt={item.name}
                  className="h-full w-full"
                  sizes="80px"
                />
              </div>

              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <DietBadge vegType={item.veg_type} jainFriendly={item.jain_friendly} />
                </div>
                <h2 className="truncate text-sm font-extrabold text-graphite">
                  {item.name}
                </h2>
                <p className="tabular-nums text-xs text-graphite-muted">
                  ₹{item.unit_price_inr} each · Line{" "}
                  <strong className="text-graphite">₹{item.line_total_inr}</strong>
                </p>
              </div>

              <div className="flex shrink-0 flex-col items-end gap-1.5">
                <div className="inline-flex items-center rounded-full border border-emerald-600/30 bg-emerald-50">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void onQtyChange(item.dish_id, item.quantity - 1)}
                    aria-label={`Decrease quantity of ${item.name}`}
                    className="rounded-l-full px-2.5 py-1 text-sm font-bold text-emerald-800 hover:bg-emerald-100 disabled:opacity-40"
                  >
                    −
                  </button>
                  <span className="tabular-nums min-w-5 text-center text-xs font-extrabold text-emerald-900">
                    {item.quantity}
                  </span>
                  <button
                    type="button"
                    disabled={busy || item.quantity >= 50}
                    onClick={() => void onQtyChange(item.dish_id, item.quantity + 1)}
                    aria-label={`Increase quantity of ${item.name}`}
                    className="rounded-r-full px-2.5 py-1 text-sm font-bold text-emerald-800 hover:bg-emerald-100 disabled:opacity-40"
                  >
                    +
                  </button>
                </div>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void onQtyChange(item.dish_id, 0)}
                  aria-label={`Remove ${item.name}`}
                  className="text-[11px] font-semibold text-rose-600 hover:underline disabled:opacity-40"
                >
                  Remove
                </button>
              </div>
            </div>
          ))}
        </GlassCard>

        <div className="space-y-4">
          <GlassCard strong className="space-y-4 p-5">
            <h2 className="text-xs font-extrabold uppercase tracking-[0.12em] text-graphite-muted">
              Bill Summary
            </h2>
            <div className="space-y-2.5 text-sm">
              <div className="flex items-center justify-between text-graphite-muted">
                <span>Item subtotal</span>
                <span className="tabular-nums font-semibold text-graphite">
                  ₹{cart.subtotal_inr}
                </span>
              </div>
              <div className="flex items-center justify-between text-xs text-graphite-muted">
                <span>Pricing source</span>
                <span className="font-bold text-emerald-700">Server-verified</span>
              </div>
            </div>
            <div className="flex items-center justify-between border-t border-black/[0.06] pt-3.5 text-lg font-extrabold text-graphite">
              <span>Total</span>
              <span className="tabular-nums accent-text">₹{cart.subtotal_inr}</span>
            </div>

            {cart.subtotal_inr > 2000 && (
              <p className="rounded-xl bg-amber-50 px-3.5 py-2.5 text-xs font-medium text-amber-950 ring-1 ring-amber-200">
                Totals strictly above ₹2,000 require{" "}
                <strong>two separate explicit confirmations</strong> at checkout.
              </p>
            )}

            <Link href="/checkout" className="block pt-1">
              <GradientButton className="w-full py-3.5 text-sm">
                Preview Order →
              </GradientButton>
            </Link>
          </GlassCard>

          <p className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs leading-relaxed text-amber-950">
            <strong>Safety notice:</strong> Previewing never places an order automatically. Catalog records do not include complete ingredient or cross-contamination data.
          </p>
        </div>
      </div>
    </div>
  );
}
