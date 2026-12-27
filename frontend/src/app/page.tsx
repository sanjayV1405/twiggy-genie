"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { FoodImage } from "@/components/ui/FoodImage";
import { CeramicPlate, OfflineStateCard } from "@/components/ui/LiquidGlass";
import { GradientButton, LoadingSkeleton } from "@/components/ui/Primitives";
import { CuisineVisualBanner } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { fetchOrders, fetchRestaurants } from "@/lib/api";
import { getDishImage } from "@/lib/images";
import type { OrderResponse, RestaurantSummary } from "@/lib/types";

const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];

const POPULAR_CUISINES = [
  { name: "South Indian", image: "/images/south-indian.jpg" },
  { name: "North Indian", image: "/images/north-indian-2.jpg" },
  { name: "Biryani", image: "/images/biryani-2.jpg" },
  { name: "Chinese", image: "/images/chinese.jpg" },
  { name: "Healthy", image: "/images/healthy-2.jpg" },
  { name: "Seafood", image: "/images/seafood.jpg" },
  { name: "Street Food", image: "/images/street-food.jpg" },
  { name: "Desserts", image: "/images/desserts-2.jpg" },
];

const DIET_CHIPS = [
  { value: "", label: "All" },
  { value: "veg", label: "Veg" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Egg" },
];

export default function HomePage() {
  const { token, profile } = useAuth();
  const [city, setCity] = useState("Chennai");
  const [diet, setDiet] = useState("");
  const [selectedCuisine, setSelectedCuisine] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [activeSearch, setActiveSearch] = useState("");
  const [restaurants, setRestaurants] = useState<RestaurantSummary[]>([]);
  const [recentOrders, setRecentOrders] = useState<OrderResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (profile?.city) setCity(profile.city);
  }, [profile?.city]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(false);
    fetchRestaurants({
      city,
      cuisine: selectedCuisine || undefined,
      diet: diet || undefined,
      page: 1,
      page_size: 40,
    })
      .then((res) => {
        if (active) setRestaurants(res.items);
      })
      .catch(() => {
        if (active) {
          setRestaurants([]);
          setLoadError(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [city, selectedCuisine, diet, retryKey]);

  useEffect(() => {
    if (!token) {
      setRecentOrders([]);
      return;
    }
    fetchOrders(token)
      .then((res) => setRecentOrders(res.items.slice(0, 3)))
      .catch(() => setRecentOrders([]));
  }, [token]);

  // Search directly on Home without navigating away
  const visibleRestaurants = useMemo(() => {
    const q = activeSearch.trim().toLowerCase();
    if (!q) return restaurants.slice(0, 9);
    return restaurants.filter(
      (r) =>
        r.name.toLowerCase().includes(q) ||
        r.cuisine.toLowerCase().includes(q) ||
        r.description.toLowerCase().includes(q)
    );
  }, [restaurants, activeSearch]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setActiveSearch(searchInput.trim());
    document.getElementById("home-restaurants")?.scrollIntoView({ behavior: "smooth" });
  }

  function clearFilters() {
    setSearchInput("");
    setActiveSearch("");
    setSelectedCuisine("");
    setDiet("");
  }

  const isFiltered = Boolean(activeSearch || selectedCuisine || diet);

  return (
    <div className="space-y-10 md:space-y-12">
      {/* Clean Food-First Hero */}
      <section className="animate-rise-in overflow-hidden rounded-[24px] border border-line bg-white shadow-[0_6px_26px_-12px_rgba(41,41,41,0.08)]">
        <div className="grid items-center gap-8 p-6 sm:p-9 lg:grid-cols-[1.12fr_0.88fr] lg:p-11">
          <div className="space-y-5">
            <div className="flex items-center">
              <BrandLogo size="sm" />
            </div>
            <h1 className="text-3xl font-extrabold leading-[1.08] tracking-[-0.03em] text-graphite sm:text-5xl">
              Fresh food, <span className="text-brand">ordered simply.</span>
            </h1>

            <p className="max-w-lg text-base leading-relaxed text-graphite-muted">
              Browse top kitchens near you, pick your favorite dishes, and enjoy
              warm meals delivered to your door.
            </p>

            {/* In-place Home Search */}
            <form
              onSubmit={handleSearch}
              className="flex flex-col gap-2 rounded-2xl border border-line bg-pearl p-2 sm:flex-row sm:items-center sm:rounded-full"
            >
              <select
                id="home-city"
                name="city"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                aria-label="Select city"
                className="rounded-xl border border-line bg-white px-3.5 py-2.5 text-sm font-semibold text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35 sm:rounded-full"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>

              <input
                id="home-search"
                name="search"
                type="text"
                value={searchInput}
                onChange={(e) => {
                  setSearchInput(e.target.value);
                  if (!e.target.value.trim()) setActiveSearch("");
                }}
                placeholder="Search restaurants or cuisines…"
                aria-label="Search restaurants or cuisines"
                className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm font-medium text-graphite placeholder:text-graphite-muted/80 focus:outline-none"
              />

              <GradientButton type="submit" className="shrink-0 px-6 py-2.5 text-sm">
                Search
              </GradientButton>
            </form>

            <div className="flex flex-wrap items-center gap-3">
              <Link
                href={`/restaurants?city=${encodeURIComponent(city)}`}
                className="btn-blush inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-semibold transition active:scale-[0.97]"
              >
                Explore all in {city}
              </Link>
              <Link
                href="/chat"
                className="px-2 py-2 text-sm font-semibold text-graphite-muted transition hover:text-brand"
              >
                Need help deciding? Ask Genie →
              </Link>
            </div>
          </div>

          {/* Crisp Food Photography Collage */}
          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2 overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/hero-feast.jpg"
                alt="Freshly prepared biryani dish"
                priority
                className="aspect-[16/9] w-full"
                sizes="(max-width: 1024px) 100vw, 45vw"
              />
            </div>
            <div className="overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/north-indian.jpg"
                alt="Warm North Indian curry"
                className="aspect-[4/3] w-full"
                sizes="(max-width: 1024px) 50vw, 22vw"
              />
            </div>
            <div className="overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/healthy.jpg"
                alt="Fresh salad bowl"
                className="aspect-[4/3] w-full"
                sizes="(max-width: 1024px) 50vw, 22vw"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Popular Cuisines (Filters Right on Home) */}
      <section className="animate-rise-delay-1 space-y-4">
        <div className="flex items-end justify-between gap-4">
          <h2 className="text-xl font-extrabold tracking-tight text-graphite sm:text-2xl">
            Popular cuisines
          </h2>
          {selectedCuisine && (
            <button
              type="button"
              onClick={() => setSelectedCuisine("")}
              className="text-xs font-bold text-brand hover:underline"
            >
              Clear cuisine
            </button>
          )}
        </div>

        <div className="no-scrollbar flex gap-4 overflow-x-auto pb-2">
          {POPULAR_CUISINES.map((c) => {
            const active = selectedCuisine === c.name;
            return (
              <button
                key={c.name}
                type="button"
                onClick={() => {
                  setSelectedCuisine(active ? "" : c.name);
                  document
                    .getElementById("home-restaurants")
                    ?.scrollIntoView({ behavior: "smooth" });
                }}
                className="group flex shrink-0 flex-col items-center gap-2 focus:outline-none"
              >
                <CeramicPlate
                  className={`h-24 w-24 sm:h-28 sm:w-28 ${
                    active ? "ring-2 ring-brand ring-offset-2 ring-offset-pearl" : ""
                  }`}
                >
                  <FoodImage
                    src={c.image}
                    alt={c.name}
                    className="h-full w-full"
                    sizes="112px"
                  />
                </CeramicPlate>
                <span
                  className={`text-xs font-bold transition-colors ${
                    active ? "text-brand" : "text-graphite group-hover:text-brand"
                  }`}
                >
                  {c.name}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Live Restaurants Section */}
      <section id="home-restaurants" className="animate-rise-delay-2 scroll-mt-24 space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-xl font-extrabold tracking-tight text-graphite sm:text-2xl">
              {activeSearch
                ? `Results for "${activeSearch}" in ${city}`
                : selectedCuisine
                  ? `${selectedCuisine} in ${city}`
                  : `Featured restaurants in ${city}`}
            </h2>
            {!loading && !loadError && (
              <p className="mt-0.5 text-sm text-graphite-muted">
                {visibleRestaurants.length} open restaurant(s) available
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {DIET_CHIPS.map((d) => (
              <button
                key={d.value || "all"}
                type="button"
                onClick={() => setDiet(d.value)}
                className={`rounded-full px-4 py-1.5 text-xs font-bold transition ${
                  diet === d.value
                    ? "bg-brand text-white"
                    : "border border-line bg-white text-graphite-muted hover:text-graphite"
                }`}
              >
                {d.label}
              </button>
            ))}
            {isFiltered && (
              <button
                type="button"
                onClick={clearFilters}
                className="rounded-full px-3 py-1.5 text-xs font-semibold text-brand hover:underline"
              >
                Reset
              </button>
            )}
          </div>
        </div>

        {loading ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <LoadingSkeleton key={i} className="h-64" />
            ))}
          </div>
        ) : loadError ? (
          <OfflineStateCard
            onRetry={() => setRetryKey((k) => k + 1)}
            action={
              <Link
                href="/restaurants"
                className="btn-blush rounded-full px-5 py-2.5 text-xs font-bold"
              >
                Open Explore
              </Link>
            }
          />
        ) : visibleRestaurants.length === 0 ? (
          <div className="surface-card rounded-[18px] p-10 text-center">
            <p className="text-base font-bold text-graphite">
              No restaurants matched your search
            </p>
            <p className="mt-1 text-sm text-graphite-muted">
              Try a different keyword, cuisine, or city.
            </p>
            {isFiltered && (
              <button
                type="button"
                onClick={clearFilters}
                className="btn-blush mt-4 rounded-full px-5 py-2 text-xs font-bold"
              >
                Show all restaurants
              </button>
            )}
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {visibleRestaurants.map((r) => (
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
                      <h3 className="truncate text-base font-bold text-graphite transition-colors group-hover:text-brand">
                        {r.name}
                      </h3>
                      <span className="tabular-nums shrink-0 text-xs font-bold text-graphite-muted">
                        {"₹".repeat(r.price_band)}
                      </span>
                    </div>
                    <p className="tabular-nums text-xs font-medium text-graphite-muted">
                      ~{r.estimated_eta_minutes} min
                      {r.eta_is_estimated ? " (est.)" : ""} ·{" "}
                      <span className="font-semibold text-success">Open now</span>
                    </p>
                  </div>
                </article>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Recently Ordered (only shown when customer has real order history) */}
      {recentOrders.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-end justify-between gap-4">
            <h2 className="text-xl font-extrabold tracking-tight text-graphite sm:text-2xl">
              Recently ordered
            </h2>
            <Link href="/orders" className="text-sm font-semibold text-brand hover:underline">
              View all orders →
            </Link>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            {recentOrders.map((o) => {
              const firstItem = o.items[0];
              return (
                <Link
                  key={o.id}
                  href={`/orders/${o.id}`}
                  className="surface-card flex items-center gap-3.5 rounded-[18px] p-3.5 transition hover:shadow-glass-hover"
                >
                  <div className="relative h-16 w-16 shrink-0 overflow-hidden rounded-xl">
                    <FoodImage
                      src={getDishImage(firstItem?.dish_name_snapshot, null, firstItem?.dish_id)}
                      alt={firstItem?.dish_name_snapshot ?? "Order"}
                      className="h-full w-full"
                      sizes="64px"
                    />
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-bold text-graphite">
                      {firstItem?.dish_name_snapshot ?? `Order #${o.id.slice(0, 6).toUpperCase()}`}
                    </p>
                    <p className="tabular-nums text-xs text-graphite-muted">
                      ₹{o.total_inr} · <span className="capitalize">{o.status.replaceAll("_", " ")}</span>
                    </p>
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      )}

      {/* Subtle Optional Genie Assistant Banner */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-[20px] border border-brand/15 bg-blush/70 px-6 py-5">
        <div className="space-y-1">
          <h2 className="text-base font-extrabold text-graphite">
            Not sure what to eat?
          </h2>
          <p className="text-sm text-graphite-muted">
            Ask Genie for meal suggestions tailored to your taste, budget, and dietary needs.
          </p>
        </div>
        <Link
          href="/chat"
          className="btn-primary rounded-full px-6 py-2.5 text-sm font-semibold transition active:scale-[0.97]"
        >
          Ask Genie →
        </Link>
      </section>
    </div>
  );
}
