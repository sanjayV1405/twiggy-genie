"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  AllergenChip,
  DietBadge,
  ErrorBanner,
  GlassCard,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { CuisineVisualBanner } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { fetchRestaurantMenu } from "@/lib/api";
import type { RestaurantMenuResponse } from "@/lib/types";

export default function RestaurantDetailPage() {
  const params = useParams<{ id: string }>();
  const restaurantId = params.id;
  const { token, profile } = useAuth();
  const { cart, addItem, busy } = useCart();

  const [menu, setMenu] = useState<RestaurantMenuResponse | null>(null);
  const [dietFilter, setDietFilter] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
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
  }, [restaurantId, dietFilter, maxPrice, profile?.allergens]);

  async function handleAdd(dishId: string, dishName: string) {
    setFeedback(null);
    if (!token) {
      setFeedback({ kind: "err", text: "Please sign in on the Profile page first." });
      return;
    }
    try {
      await addItem(dishId, 1);
      setFeedback({ kind: "ok", text: `Added ${dishName} to your cart.` });
    } catch (err: unknown) {
      setFeedback({
        kind: "err",
        text: err instanceof Error ? err.message : "Could not add dish.",
      });
    }
  }

  if (loading && !menu) {
    return (
      <div className="space-y-4">
        <LoadingSkeleton className="h-56" />
        <LoadingSkeleton className="h-28" />
        <LoadingSkeleton className="h-28" />
      </div>
    );
  }

  if (error || !menu) {
    return <ErrorBanner message={error ?? "Restaurant not found."} />;
  }

  const r = menu.restaurant;

  return (
    <div className="space-y-6 pb-20">
      <Link
        href="/restaurants"
        className="inline-flex items-center gap-1 rounded-full bg-white/75 px-3.5 py-1.5 text-xs font-semibold text-ink-muted hover:bg-white hover:text-ink"
      >
        ← Back to Explore
      </Link>

      <GlassCard strong className="overflow-hidden">
        <CuisineVisualBanner cuisine={r.cuisine} height="h-44 sm:h-56" label={r.is_open ? "Open now" : "Closed"} />
        <div className="space-y-2 p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-2xl font-extrabold text-ink">{r.name}</h1>
            <span className="rounded-full bg-amber-50 px-3 py-1 text-sm font-bold text-amber-800">
              ★ {r.rating.toFixed(1)}
            </span>
          </div>
          <p className="text-sm text-ink-muted">
            {r.city} · {r.cuisine} · {r.open_hours} · ~{r.estimated_eta_minutes} min
            {r.eta_is_estimated ? " (est.)" : ""}
          </p>
          {/* Rendered strictly as plain text — never HTML */}
          <p className="text-sm text-ink-muted">{r.description}</p>
        </div>
      </GlassCard>

      <div className="rounded-2xl border border-amber-200/80 bg-amber-50/85 px-4 py-3 text-xs text-amber-900">
        <strong>Allergen notice:</strong> {menu.safety_note}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {["", "veg", "jain", "eggetarian"].map((d) => (
          <button
            key={d || "all"}
            type="button"
            onClick={() => setDietFilter(d)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
              dietFilter === d
                ? "accent-gradient text-white shadow-accent"
                : "bg-white/80 text-ink-muted hover:bg-white"
            }`}
          >
            {d ? d.charAt(0).toUpperCase() + d.slice(1) : "All items"}
          </button>
        ))}
        <select
          value={maxPrice}
          onChange={(e) => setMaxPrice(e.target.value)}
          aria-label="Filter by maximum price"
          className="rounded-full bg-white/80 px-3.5 py-1.5 text-xs font-semibold text-ink ring-1 ring-slate-200/70 focus:outline-none"
        >
          <option value="">Any price</option>
          <option value="200">Under ₹200</option>
          <option value="300">Under ₹300</option>
          <option value="450">Under ₹450</option>
        </select>
      </div>

      {feedback && (
        <div
          role="status"
          className={`rounded-2xl px-4 py-3 text-sm font-medium ${
            feedback.kind === "ok"
              ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200"
              : "bg-rose-50 text-rose-800 ring-1 ring-rose-200"
          }`}
        >
          {feedback.text}
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {menu.dishes.length === 0 ? (
          <GlassCard className="col-span-full p-8 text-center text-sm text-ink-muted">
            No dishes match your active dietary/allergen filters.
          </GlassCard>
        ) : (
          menu.dishes.map((d) => (
            <GlassCard key={d.id} className="flex items-center justify-between gap-4 p-4">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <DietBadge vegType={d.veg_type} jainFriendly={d.jain_friendly} />
                  <span className="text-[11px] font-medium text-ink-muted">
                    {d.id} · ★ {d.rating.toFixed(1)} · {d.prep_minutes}m
                  </span>
                </div>
                <h2 className="text-sm font-bold text-ink">{d.name}</h2>
                <p className="text-sm font-semibold text-indigo-700">₹{d.price}</p>
                {d.allergens.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-0.5">
                    {d.allergens.map((a) => (
                      <AllergenChip key={a} name={a} />
                    ))}
                  </div>
                )}
              </div>
              <button
                type="button"
                disabled={busy || !r.is_open}
                onClick={() => void handleAdd(d.id, d.name)}
                aria-label={`Add ${d.name} to cart`}
                className="accent-gradient flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-lg font-bold text-white shadow-accent transition hover:scale-105 active:scale-95 disabled:opacity-40"
              >
                +
              </button>
            </GlassCard>
          ))
        )}
      </div>

      {cart.item_count > 0 && (
        <div className="fixed inset-x-4 bottom-20 z-30 mx-auto max-w-md md:bottom-6">
          <Link href="/cart">
            <GlassCard
              strong
              className="flex items-center justify-between px-5 py-3 shadow-glass-hover"
            >
              <span className="text-sm font-bold text-ink">
                {cart.item_count} item(s) · ₹{cart.subtotal_inr}
              </span>
              <GradientButton className="px-4 py-2 text-xs">
                View Cart →
              </GradientButton>
            </GlassCard>
          </Link>
        </div>
      )}
    </div>
  );
}
