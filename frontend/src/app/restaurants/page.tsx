"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { OfflineStateCard } from "@/components/ui/LiquidGlass";
import { LoadingSkeleton } from "@/components/ui/Primitives";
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
  { value: "", label: "All" },
  { value: "veg", label: "Veg" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Egg" },
];

function RestaurantsContent() {
  const { profile } = useAuth();
  const searchParams = useSearchParams();
  const [city, setCity] = useState(searchParams.get("city") ?? "");
  const [cuisine, setCuisine] = useState(searchParams.get("cuisine") ?? "");
  const [diet, setDiet] = useState("");
  const [minRating, setMinRating] = useState<string>("");
  const [maxPriceBand, setMaxPriceBand] = useState<string>("");
  const [maxEta, setMaxEta] = useState<string>("");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<RestaurantSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    const paramCuisine = searchParams.get("cuisine");
    const paramCity = searchParams.get("city");
    if (paramCuisine !== null) setCuisine(paramCuisine);
    if (paramCity !== null) setCity(paramCity);
  }, [searchParams]);

  useEffect(() => {
    if (profile?.city && !city && !searchParams.get("city")) {
      setCity(profile.city);
    }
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
      max_price_band: maxPriceBand ? Number(maxPriceBand) : undefined,
      max_eta_minutes: maxEta ? Number(maxEta) : undefined,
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
  }, [city, cuisine, diet, minRating, maxPriceBand, maxEta, page, retryKey]);

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (r) =>
        r.name.toLowerCase().includes(q) ||
        r.cuisine.toLowerCase().includes(q)
    );
  }, [items, query]);

  return (
    <div className="space-y-6">
      <div className="animate-rise-in flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-[-0.03em] text-graphite sm:text-4xl">
            Explore restaurants
          </h1>
          <p className="mt-1 text-sm text-graphite-muted">
            {loading
              ? "Finding open kitchens…"
              : error
                ? "Restaurant list temporarily unavailable"
                : `${total} open restaurant(s) available`}
          </p>
        </div>
        <Link
          href="/chat"
          className="btn-blush inline-flex items-center gap-1.5 rounded-full px-5 py-2.5 text-xs font-bold transition active:scale-[0.97]"
        >
          Ask Genie for help →
        </Link>
      </div>

      {/* Simple Filter Surface */}
      <div className="surface-card space-y-4 rounded-[18px] p-4 sm:p-5">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <input
            id="explore-search"
            name="search"
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by name…"
            aria-label="Filter restaurants by name"
            className="rounded-xl border border-line bg-pearl px-3.5 py-2.5 text-sm font-medium text-graphite placeholder:text-graphite-muted/80 focus:outline-none focus:ring-2 focus:ring-brand/35 lg:col-span-2"
          />

          <select
            id="explore-city"
            name="city"
            value={city}
            onChange={(e) => {
              setCity(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by city"
            className="rounded-xl border border-line bg-pearl px-3.5 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
          >
            {CITIES.map((c) => (
              <option key={c || "all"} value={c}>
                {c || "All cities"}
              </option>
            ))}
          </select>

          <select
            id="explore-rating"
            name="minRating"
            value={minRating}
            onChange={(e) => {
              setMinRating(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by minimum rating"
            className="rounded-xl border border-line bg-pearl px-3.5 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
          >
            <option value="">Any rating</option>
            <option value="3.5">3.5+ ★</option>
            <option value="4.0">4.0+ ★</option>
            <option value="4.5">4.5+ ★</option>
          </select>

          <select
            id="explore-price"
            name="maxPriceBand"
            value={maxPriceBand}
            onChange={(e) => {
              setMaxPriceBand(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by price range"
            className="rounded-xl border border-line bg-pearl px-3.5 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
          >
            <option value="">Any price</option>
            <option value="1">₹ Budget</option>
            <option value="2">₹₹ Moderate</option>
            <option value="3">₹₹₹ Premium</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2 border-t border-line pt-3">
          {DIETS.map((d) => (
            <button
              key={d.value || "all"}
              type="button"
              onClick={() => {
                setDiet(d.value);
                setPage(1);
              }}
              className={`shrink-0 rounded-full px-3.5 py-1.5 text-xs font-bold transition ${
                diet === d.value
                  ? "bg-brand text-white"
                  : "border border-line bg-white text-graphite-muted hover:text-graphite"
              }`}
            >
              {d.label}
            </button>
          ))}
          <select
            id="explore-eta"
            name="maxEta"
            value={maxEta}
            onChange={(e) => {
              setMaxEta(e.target.value);
              setPage(1);
            }}
            aria-label="Filter by delivery time"
            className="rounded-full border border-line bg-white px-3.5 py-1.5 text-xs font-bold text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
          >
            <option value="">Any ETA</option>
            <option value="35">Under 35 min</option>
            <option value="45">Under 45 min</option>
            <option value="60">Under 60 min</option>
          </select>

          <div className="no-scrollbar flex w-full gap-2 overflow-x-auto pt-1">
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
                    ? "bg-blush text-brand-deep ring-1 ring-brand/25"
                    : "bg-pearl text-graphite-muted hover:bg-neutral-100 hover:text-graphite"
                }`}
              >
                {c || "All cuisines"}
              </button>
            ))}
          </div>
        </div>
      </div>

      {error ? (
        <OfflineStateCard onRetry={() => setRetryKey((k) => k + 1)} />
      ) : loading ? (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <LoadingSkeleton key={i} className="h-64" />
          ))}
        </div>
      ) : filteredItems.length === 0 ? (
        <div className="surface-card rounded-[18px] p-12 text-center">
          <p className="text-lg font-extrabold text-graphite">No matching restaurants</p>
          <p className="mt-1.5 text-sm text-graphite-muted">
            Try clearing a filter or exploring another city.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filteredItems.map((r) => (
            <Link key={r.id} href={`/restaurants/${r.id}`} className="group">
              <article className="surface-card ease-spring overflow-hidden rounded-[18px] transition-[transform,box-shadow] duration-200 group-hover:-translate-y-1 group-hover:shadow-glass-hover">
                <CuisineVisualBanner
                  cuisine={r.cuisine}
                  seed={r.id}
                  height="h-44"
                  label={r.cuisine}
                  badge={`★ ${r.rating.toFixed(1)}`}
                />
                <div className="space-y-1 p-4">
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="truncate text-base font-bold text-graphite transition-colors group-hover:text-brand">
                      {r.name}
                    </h2>
                    <span className="tabular-nums shrink-0 text-xs font-bold text-graphite-muted">
                      {"₹".repeat(r.price_band)}
                    </span>
                  </div>
                  <p className="tabular-nums text-xs font-medium text-graphite-muted">
                    {r.city} · ~{r.estimated_eta_minutes} min
                    {r.eta_is_estimated ? " (est.)" : ""} ·{" "}
                    <span className="font-semibold text-success">Open now</span>
                  </p>
                </div>
              </article>
            </Link>
          ))}
        </div>
      )}

      {totalPages > 1 && !error && (
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="liquid-pill rounded-full px-5 py-2 text-xs font-bold text-graphite transition hover:bg-neutral-50 disabled:opacity-40"
          >
            ← Previous
          </button>
          <span className="tabular-nums text-xs font-semibold text-graphite-muted">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="liquid-pill rounded-full px-5 py-2 text-xs font-bold text-graphite transition hover:bg-neutral-50 disabled:opacity-40"
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}

export default function RestaurantsPage() {
  return (
    <Suspense
      fallback={
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <LoadingSkeleton key={i} className="h-64" />
          ))}
        </div>
      }
    >
      <RestaurantsContent />
    </Suspense>
  );
}
