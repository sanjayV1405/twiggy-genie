"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BackendHealthCard } from "@/components/BackendHealthCard";
import { FoodImage } from "@/components/ui/FoodImage";
import { CeramicPlate, OfflineStateCard } from "@/components/ui/LiquidGlass";
import { GradientButton, LoadingSkeleton } from "@/components/ui/Primitives";
import { CuisineVisualBanner } from "@/components/ui/Visuals";
import { useAuth } from "@/context/AuthContext";
import { fetchRestaurants } from "@/lib/api";
import type { RestaurantSummary } from "@/lib/types";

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
  { value: "veg", label: "Pure Veg" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Egg" },
];

export default function HomePage() {
  const router = useRouter();
  const { profile } = useAuth();
  const [city, setCity] = useState("Chennai");
  const [diet, setDiet] = useState("");
  const [query, setQuery] = useState("");
  const [featured, setFeatured] = useState<RestaurantSummary[]>([]);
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
      diet: diet || undefined,
      min_rating: 4.0,
      page: 1,
      page_size: 6,
    })
      .then((res) => {
        if (active) setFeatured(res.items);
      })
      .catch(() => {
        if (active) {
          setFeatured([]);
          setLoadError(true);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [city, diet, retryKey]);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    router.push(trimmed ? `/chat?q=${encodeURIComponent(trimmed)}` : "/chat");
  }

  return (
    <div className="space-y-10 md:space-y-14">
      {/* Food-First Hero */}
      <section className="animate-rise-in overflow-hidden rounded-[28px] bg-white shadow-[0_8px_36px_-14px_rgba(23,23,23,0.12)] ring-1 ring-black/[0.06]">
        <div className="grid items-center gap-8 p-6 sm:p-10 lg:grid-cols-[1.1fr_0.9fr] lg:p-12">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3.5 py-1 text-xs font-bold text-emerald-800 ring-1 ring-emerald-200/80">
              <span className="h-2 w-2 rounded-full bg-emerald-600" />
              Live kitchens in 6 cities
            </div>

            <h1 className="text-4xl font-extrabold leading-[1.05] tracking-[-0.035em] text-graphite sm:text-5xl">
              Your Cravings.{" "}
              <span className="accent-text block sm:inline">Our Intelligence.</span>
            </h1>

            <p className="max-w-lg text-base leading-relaxed text-graphite-muted">
              Discover great food, find the right restaurant, and let Genie help
              you choose—with verified dietary checks and explicit order
              confirmation.
            </p>

            {/* Integrated City + Search / Ask Genie Bar */}
            <form
              onSubmit={handleSearch}
              className="flex flex-col gap-2 rounded-2xl border border-black/[0.1] bg-pearl p-2 sm:flex-row sm:items-center sm:rounded-full"
            >
              <select
                id="hero-city"
                name="city"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                aria-label="Select city"
                className="rounded-xl bg-white px-3.5 py-2.5 text-sm font-semibold text-graphite ring-1 ring-black/[0.06] focus:outline-none focus:ring-2 focus:ring-[#EE4D2D]/40 sm:rounded-full"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>

              <input
                id="hero-query"
                name="query"
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Veg under ₹300, biryani, Jain…"
                aria-label="Search dishes or ask Genie"
                className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm font-medium text-graphite placeholder:text-graphite-muted/70 focus:outline-none"
              />

              <GradientButton type="submit" className="shrink-0 px-6 py-2.5 text-sm">
                Ask Genie →
              </GradientButton>
            </form>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                href={`/restaurants?city=${encodeURIComponent(city)}`}
                className="inline-flex items-center gap-2 rounded-full border border-black/[0.1] bg-white px-5 py-2.5 text-sm font-semibold text-graphite transition hover:bg-neutral-50"
              >
                Explore {city} Restaurants
              </Link>
              <Link
                href="/profile"
                className="px-2 py-2 text-sm font-semibold text-graphite-muted transition hover:text-[#EE4D2D]"
              >
                Set dietary preferences →
              </Link>
            </div>
          </div>

          {/* Authentic Multi-Photo Culinary Showcase */}
          <div className="grid grid-cols-2 gap-3">
            <div className="col-span-2 overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/hero-feast.jpg"
                alt="Freshly prepared Hyderabadi biryani"
                priority
                className="aspect-[16/9] w-full"
                sizes="(max-width: 1024px) 100vw, 45vw"
              />
            </div>
            <div className="overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/north-indian.jpg"
                alt="Rich North Indian curry bowl"
                className="aspect-[4/3] w-full"
                sizes="(max-width: 1024px) 50vw, 22vw"
              />
            </div>
            <div className="overflow-hidden rounded-2xl">
              <FoodImage
                src="/images/healthy.jpg"
                alt="Fresh vibrant healthy salad bowl"
                className="aspect-[4/3] w-full"
                sizes="(max-width: 1024px) 50vw, 22vw"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Popular Cuisines Strip (Real Photography) */}
      <section className="animate-rise-delay-1 space-y-5">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-extrabold tracking-tight text-graphite">
              What&apos;s on your mind?
            </h2>
            <p className="mt-0.5 text-sm text-graphite-muted">
              Browse all eight cuisines from our live restaurant directory
            </p>
          </div>
          <Link
            href="/restaurants"
            className="shrink-0 text-sm font-semibold text-[#EE4D2D] hover:underline"
          >
            See all →
          </Link>
        </div>

        <div className="no-scrollbar flex gap-4 overflow-x-auto pb-2">
          {POPULAR_CUISINES.map((c) => (
            <Link
              key={c.name}
              href={`/restaurants?cuisine=${encodeURIComponent(c.name)}&city=${encodeURIComponent(city)}`}
              className="group flex shrink-0 flex-col items-center gap-2.5"
            >
              <CeramicPlate className="h-24 w-24 sm:h-28 sm:w-28">
                <FoodImage
                  src={c.image}
                  alt={c.name}
                  className="h-full w-full"
                  sizes="112px"
                />
              </CeramicPlate>
              <span className="text-xs font-bold text-graphite transition-colors group-hover:text-[#EE4D2D]">
                {c.name}
              </span>
            </Link>
          ))}
        </div>
      </section>

      {/* Live Featured Restaurants in Selected City */}
      <section className="animate-rise-delay-2 space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-extrabold tracking-tight text-graphite">
              Top restaurants in {city}
            </h2>
            <p className="mt-0.5 text-sm text-graphite-muted">
              Live open kitchens rated 4.0+ near you
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {DIET_CHIPS.map((d) => (
              <button
                key={d.value || "all"}
                type="button"
                onClick={() => setDiet(d.value)}
                className={`rounded-full px-4 py-1.5 text-xs font-bold transition-all ${
                  diet === d.value
                    ? "bg-graphite text-white"
                    : "border border-black/[0.08] bg-white text-graphite-muted hover:text-graphite"
                }`}
              >
                {d.label}
              </button>
            ))}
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
            title="Couldn't load live restaurants"
            message="The restaurant service is temporarily unreachable. Please try again shortly."
            onRetry={() => setRetryKey((k) => k + 1)}
            action={
              <Link
                href="/restaurants"
                className="liquid-pill rounded-full px-5 py-2.5 text-xs font-bold text-graphite hover:bg-neutral-50"
              >
                Open Explore
              </Link>
            }
          />
        ) : featured.length === 0 ? (
          <div className="surface-card rounded-2xl p-10 text-center">
            <p className="text-base font-bold text-graphite">
              No matching open restaurants in {city}
            </p>
            <p className="mt-1 text-sm text-graphite-muted">
              Try switching to All diets or exploring another city.
            </p>
          </div>
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {featured.map((r) => (
              <Link key={r.id} href={`/restaurants/${r.id}`} className="group">
                <article className="surface-card ease-spring overflow-hidden rounded-[20px] transition-all duration-200 group-hover:-translate-y-1 group-hover:shadow-glass-hover">
                  <CuisineVisualBanner
                    cuisine={r.cuisine}
                    seed={r.id}
                    height="h-44"
                    label={r.cuisine}
                    badge={`★ ${r.rating.toFixed(1)}`}
                  />
                  <div className="space-y-1.5 p-4">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="truncate text-base font-extrabold tracking-tight text-graphite transition-colors group-hover:text-[#EE4D2D]">
                        {r.name}
                      </h3>
                      <span className="tabular-nums shrink-0 text-xs font-bold text-graphite-muted">
                        {"₹".repeat(r.price_band)}
                      </span>
                    </div>
                    <p className="tabular-nums text-xs font-medium text-graphite-muted">
                      {r.city} · ~{r.estimated_eta_minutes} min
                      {r.eta_is_estimated ? " (est.)" : ""} ·{" "}
                      <span className="font-semibold text-emerald-700">Open</span>
                    </p>
                  </div>
                </article>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* Compact How Genie Keeps Ordering Safe Strip */}
      <section className="rounded-2xl border border-emerald-200/70 bg-emerald-50/60 px-6 py-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <h2 className="text-sm font-extrabold text-emerald-950">
              How Twiggy Genie keeps every order safe
            </h2>
            <p className="max-w-2xl text-xs leading-relaxed text-emerald-900/80">
              Dietary &amp; allergen checks verified server-side · 8 live ordering tools ·
              Explicit confirmation required (two confirmations strictly above ₹2,000).
            </p>
          </div>
          <Link
            href="/chat"
            className="shrink-0 rounded-full bg-emerald-700 px-5 py-2.5 text-xs font-bold text-white transition hover:bg-emerald-800"
          >
            Chat with Genie →
          </Link>
        </div>
      </section>

      <BackendHealthCard />
    </div>
  );
}
