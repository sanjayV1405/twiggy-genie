"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ErrorBanner,
  GlassCard,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
import { CuisineVisualBanner } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { fetchRestaurants } from "@/lib/api";
import type { RestaurantSummary } from "@/lib/types";

const CITIES = ["", "Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const CUISINES = [
  "",
  "South Indian",
  "North Indian",
  "Biryani",
  "Chinese",
  "Desserts",
  "Healthy",
  "Seafood",
  "Street Food",
];
const DIETS = [
  { value: "", label: "All diets" },
  { value: "veg", label: "Veg" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Eggetarian" },
];

export default function RestaurantsPage() {
  const { profile } = useAuth();
  const [city, setCity] = useState("");
  const [cuisine, setCuisine] = useState("");
  const [diet, setDiet] = useState("");
  const [minRating, setMinRating] = useState<string>("");
  const [items, setItems] = useState<RestaurantSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.city && !city) setCity(profile.city);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.city]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchRestaurants({
      city: city || undefined,
      cuisine: cuisine || undefined,
      diet: diet || undefined,
      min_rating: minRating ? Number(minRating) : undefined,
      page,
      page_size: 12,
    })
      .then((res) => {
        if (!active) return;
        setItems(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load restaurants.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [city, cuisine, diet, minRating, page]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">
            Discover Restaurants
          </h1>
          <p className="mt-1 text-sm text-ink-muted">
            {loading ? "Loading open restaurants…" : `${total} open restaurant(s) matching your filters`}
          </p>
        </div>
        <Link
          href="/chat"
          className="rounded-full bg-white/80 px-4 py-2 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-100 hover:bg-white"
        >
          Ask Genie instead →
        </Link>
      </div>

      {/* Filters */}
      <GlassCard strong className="space-y-4 p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <select
            value={city}
            onChange={(e) => {
              setCity(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by city"
            className="rounded-2xl bg-white/85 px-4 py-2.5 text-sm text-ink ring-1 ring-slate-200/70 focus:outline-none focus:ring-2 focus:ring-indigo-400"
          >
            {CITIES.map((c) => (
              <option key={c || "all"} value={c}>
                {c || "All cities"}
              </option>
            ))}
          </select>

          <select
            value={minRating}
            onChange={(e) => {
              setMinRating(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by minimum rating"
            className="rounded-2xl bg-white/85 px-4 py-2.5 text-sm text-ink ring-1 ring-slate-200/70 focus:outline-none focus:ring-2 focus:ring-indigo-400"
          >
            <option value="">Any rating</option>
            <option value="3.5">3.5+ ★</option>
            <option value="4.0">4.0+ ★</option>
            <option value="4.5">4.5+ ★</option>
          </select>

          <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar">
            {DIETS.map((d) => (
              <button
                key={d.value || "all"}
                type="button"
                onClick={() => {
                  setDiet(d.value);
                  setPage(1);
                }}
                className={`shrink-0 rounded-full px-3.5 py-2 text-xs font-semibold transition ${
                  diet === d.value
                    ? "accent-gradient text-white shadow-accent"
                    : "bg-white/80 text-ink-muted hover:bg-white"
                }`}
              >
                {d.label}
              </button>
            ))}
          </div>
        </div>

        <div className="no-scrollbar flex gap-2 overflow-x-auto">
          {CUISINES.map((c) => (
            <button
              key={c || "all"}
              type="button"
              onClick={() => {
                setCuisine(c);
                setPage(1);
              }}
              className={`shrink-0 rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                cuisine === c
                  ? "bg-indigo-600 text-white"
                  : "bg-white/75 text-ink-muted ring-1 ring-slate-200/60 hover:bg-white"
              }`}
            >
              {c || "All cuisines"}
            </button>
          ))}
        </div>
      </GlassCard>

      {error && <ErrorBanner message={error} />}

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <LoadingSkeleton key={i} className="h-64" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <GlassCard className="p-10 text-center">
          <p className="text-base font-semibold text-ink">No matching restaurants</p>
          <p className="mt-1 text-sm text-ink-muted">
            Try clearing a filter or selecting another city.
          </p>
        </GlassCard>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((r) => (
            <Link key={r.id} href={`/restaurants/${r.id}`} className="group">
              <GlassCard className="overflow-hidden transition-all duration-200 group-hover:-translate-y-1 group-hover:shadow-glass-hover">
                <CuisineVisualBanner cuisine={r.cuisine} label={r.cuisine} />
                <div className="space-y-2 p-5">
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="text-base font-bold text-ink">{r.name}</h2>
                    <span className="shrink-0 rounded-full bg-amber-50 px-2 py-0.5 text-xs font-bold text-amber-800">
                      ★ {r.rating.toFixed(1)}
                    </span>
                  </div>
                  <p className="text-xs font-medium text-ink-muted">
                    {r.city} · {"₹".repeat(r.price_band)} · ~{r.estimated_eta_minutes} min
                    {r.eta_is_estimated ? " (est.)" : ""}
                  </p>
                </div>
              </GlassCard>
            </Link>
          ))}
        </div>
      )}

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded-full bg-white/80 px-4 py-2 text-xs font-semibold text-ink disabled:opacity-40"
          >
            ← Previous
          </button>
          <span className="text-xs font-semibold text-ink-muted">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-full bg-white/80 px-4 py-2 text-xs font-semibold text-ink disabled:opacity-40"
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
