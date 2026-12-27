"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { FoodImage } from "@/components/ui/FoodImage";
import { OfflineStateCard } from "@/components/ui/LiquidGlass";
import {
  AllergenChip,
  DietBadge,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { CuisineVisualBanner } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { fetchRestaurantMenu } from "@/lib/api";
import { getDishImage } from "@/lib/images";
import type { RestaurantMenuResponse } from "@/lib/types";

export default function RestaurantDetailPage() {
  const params = useParams<{ id: string }>();
  const restaurantId = params.id;
  const { token, profile } = useAuth();
  const { cart, addItem, updateQty, removeItem, busy } = useCart();

  const [menu, setMenu] = useState<RestaurantMenuResponse | null>(null);
  const [dietFilter, setDietFilter] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  const [feedback, setFeedback] = useState<{ kind: "ok" | "err"; text: string } | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchRestaurantMenu(restaurantId, {
      diet: dietFilter || undefined,
      max_price: maxPrice ? Number(maxPrice) : undefined,
      exclude_allergens: profile?.allergens?.length
        ? profile.allergens.join(",")
        : undefined,
    })
      .then((res) => {
        if (active) setMenu(res);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load menu.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [restaurantId, dietFilter, maxPrice, profile?.allergens, retryKey]);

  function getQtyInCart(dishId: string): number {
    return cart.items.find((i) => i.dish_id === dishId)?.quantity ?? 0;
  }

  async function handleAdd(dishId: string, dishName: string) {
    setFeedback(null);
    if (!token) {
      setFeedback({ kind: "err", text: "Please sign in first to add items to your cart." });
      return;
    }
    try {
      await addItem(dishId, 1);
      setFeedback({ kind: "ok", text: `Added ${dishName} to your cart.` });
    } catch (err: unknown) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : "Could not add this dish.",
      });
    }
  }

  async function handleQty(dishId: string, nextQty: number) {
    setFeedback(null);
    try {
      if (nextQty <= 0) await removeItem(dishId);
      else await updateQty(dishId, nextQty);
    } catch (err: unknown) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : "Could not update quantity.",
      });
    }
  }

  if (loading && !menu) {
    return (
      <div className="space-y-4">
        <LoadingSkeleton className="h-64" />
        <LoadingSkeleton className="h-28" />
        <LoadingSkeleton className="h-28" />
      </div>
    );
  }

  if (error || !menu) {
    return (
      <div className="space-y-4">
        <Link
          href="/restaurants"
          className="liquid-pill inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold text-graphite-muted transition hover:bg-neutral-50 hover:text-graphite"
        >
          ← Back to Explore
        </Link>
        <OfflineStateCard
          title="Couldn't load this menu"
          message="Please try again or go back to browse other restaurants."
          onRetry={() => setRetryKey((k) => k + 1)}
          action={
            <Link
              href="/restaurants"
              className="btn-blush rounded-full px-5 py-2.5 text-xs font-bold"
            >
              Back to Explore
            </Link>
          }
        />
      </div>
    );
  }

  const r = menu.restaurant;

  return (
    <div className="space-y-6 pb-24">
      <Link
        href="/restaurants"
        className="liquid-pill inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold text-graphite-muted transition hover:bg-neutral-50 hover:text-graphite"
      >
        ← Back to Explore
      </Link>

      <article className="surface-card animate-rise-in overflow-hidden rounded-[22px]">
        <CuisineVisualBanner
          cuisine={r.cuisine}
          seed={r.id}
          height="h-52 sm:h-64"
          label={r.is_open ? "Open now" : "Closed"}
          badge={`★ ${r.rating.toFixed(1)}`}
          title={r.name}
          priority
        />
        <div className="space-y-2 p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm font-medium text-graphite-muted">
            <span>
              {r.city} · {r.cuisine} · {"₹".repeat(r.price_band)} · {r.open_hours}
            </span>
            <span className="tabular-nums rounded-full border border-line bg-pearl px-3 py-1 text-xs font-bold text-graphite">
              ~{r.estimated_eta_minutes} min{r.eta_is_estimated ? " (est.)" : ""}
            </span>
          </div>
          {/* Rendered strictly as plain text */}
          <p className="max-w-3xl text-sm leading-relaxed text-graphite-muted">
            {r.description}
          </p>
        </div>
      </article>

      <div className="flex items-start gap-2.5 rounded-2xl border border-line bg-white px-4 py-3 text-xs leading-relaxed text-graphite-muted">
        <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-blush text-[11px] font-bold text-brand">
          i
        </span>
        <p>
          <strong className="text-graphite">Allergen information:</strong> {menu.safety_note}
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-extrabold tracking-tight text-graphite">
          Menu ({menu.dishes.length})
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          {["", "veg", "jain", "eggetarian"].map((d) => (
            <button
              key={d || "all"}
              type="button"
              onClick={() => setDietFilter(d)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-bold transition ${
                dietFilter === d
                  ? "bg-brand text-white"
                  : "border border-line bg-white text-graphite-muted hover:text-graphite"
              }`}
            >
              {d ? d.charAt(0).toUpperCase() + d.slice(1) : "All"}
            </button>
          ))}
          <select
            id="menu-max-price"
            name="maxPrice"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            aria-label="Filter by maximum price"
            className="rounded-full border border-line bg-white px-3.5 py-1.5 text-xs font-bold text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
          >
            <option value="">Any price</option>
            <option value="200">Under ₹200</option>
            <option value="300">Under ₹300</option>
            <option value="450">Under ₹450</option>
          </select>
        </div>
      </div>

      {feedback && (
        <div
          role="status"
          className={`animate-rise-in rounded-2xl px-4 py-3 text-sm font-semibold ${
            feedback.kind === "ok"
              ? "border border-success/25 bg-emerald-50 text-success"
              : "border border-brand/25 bg-blush text-brand-deep"
          }`}
        >
          {feedback.text}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {menu.dishes.length === 0 ? (
          <div className="surface-card col-span-full rounded-[18px] p-10 text-center text-sm font-medium text-graphite-muted">
            No dishes match your selected filters.
          </div>
        ) : (
          menu.dishes.map((d) => {
            const qty = getQtyInCart(d.id);
            const dishImg = getDishImage(d.name, r.cuisine, d.id);
            return (
              <article
                key={d.id}
                className="group surface-card flex gap-4 rounded-[18px] p-3.5 transition-shadow hover:shadow-glass-hover"
              >
                <div className="relative h-28 w-28 shrink-0 overflow-hidden rounded-xl sm:h-32 sm:w-32">
                  <FoodImage
                    src={dishImg}
                    alt={d.name}
                    className="h-full w-full"
                    sizes="128px"
                  />
                </div>

                <div className="flex min-w-0 flex-1 flex-col justify-between">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <DietBadge vegType={d.veg_type} jainFriendly={d.jain_friendly} />
                      <span className="tabular-nums text-[11px] font-medium text-graphite-muted">
                        ★ {d.rating.toFixed(1)} · {d.prep_minutes}m
                      </span>
                    </div>
                    <h3 className="truncate text-sm font-bold text-graphite sm:text-base">
                      {d.name}
                    </h3>
                    {d.allergens.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-0.5">
                        {d.allergens.map((a) => (
                          <AllergenChip key={a} name={a} />
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-2 flex items-center justify-between gap-2">
                    <span className="tabular-nums text-base font-extrabold text-graphite">
                      ₹{d.price}
                    </span>

                    {qty > 0 ? (
                      <div className="inline-flex items-center rounded-full border border-success/30 bg-emerald-50">
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void handleQty(d.id, qty - 1)}
                          aria-label={`Decrease ${d.name}`}
                          className="rounded-l-full px-3 py-1 text-sm font-bold text-success hover:bg-emerald-100"
                        >
                          −
                        </button>
                        <span className="tabular-nums min-w-6 text-center text-xs font-extrabold text-success">
                          {qty}
                        </span>
                        <button
                          type="button"
                          disabled={busy || qty >= 50}
                          onClick={() => void handleQty(d.id, qty + 1)}
                          aria-label={`Increase ${d.name}`}
                          className="rounded-r-full px-3 py-1 text-sm font-bold text-success hover:bg-emerald-100"
                        >
                          +
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        disabled={busy || !r.is_open}
                        onClick={() => void handleAdd(d.id, d.name)}
                        className="btn-blush rounded-full px-5 py-1.5 text-xs font-extrabold transition active:scale-95 disabled:opacity-40"
                      >
                        ADD
                      </button>
                    )}
                  </div>
                </div>
              </article>
            );
          })
        )}
      </div>

      {cart.item_count > 0 && (
        <div className="fixed inset-x-4 bottom-20 z-30 mx-auto max-w-md md:bottom-6">
          <Link href="/cart">
            <div className="glass-chrome flex items-center justify-between rounded-full px-5 py-2.5">
              <span className="tabular-nums text-sm font-bold text-graphite">
                {cart.item_count} item(s) · ₹{cart.subtotal_inr}
              </span>
              <GradientButton className="px-5 py-2 text-xs">
                View Cart →
              </GradientButton>
            </div>
          </Link>
        </div>
      )}
    </div>
  );
}
