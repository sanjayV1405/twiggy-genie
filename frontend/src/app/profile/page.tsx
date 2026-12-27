"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import {
  ErrorBanner,
  GlassCard,
  GradientButton,
} from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { fetchOrders, loginUser, registerUser, updateProfile } from "@/lib/api";
import type { DietType, OrderResponse } from "@/lib/types";

const DIETS: DietType[] = ["veg", "jain", "eggetarian", "nonveg"];
const CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"];
const ALLERGEN_OPTIONS = [
  "peanut",
  "dairy",
  "gluten",
  "soy",
  "tree_nut",
  "egg",
  "shellfish",
];

export default function ProfilePage() {
  const { token, profile, setToken, refreshProfile, logout } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [diet, setDiet] = useState<DietType>("veg");
  const [city, setCity] = useState("Bengaluru");
  const [address, setAddress] = useState("");
  const [budget, setBudget] = useState("500");
  const [allergens, setAllergens] = useState<string[]>([]);
  const [orders, setOrders] = useState<OrderResponse[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!profile) return;
    setDisplayName(profile.display_name);
    setDiet(profile.diet);
    setCity(profile.city);
    setAddress(profile.default_address ?? "");
    setBudget(profile.budget_inr ? String(profile.budget_inr) : "");
    setAllergens(profile.allergens);
  }, [profile]);

  useEffect(() => {
    if (!token) {
      setOrders([]);
      return;
    }
    fetchOrders(token)
      .then((res) => setOrders(res.items))
      .catch(() => setOrders([]));
  }, [token]);

  function toggleAllergen(a: string) {
    setAllergens((prev) =>
      prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]
    );
  }

  async function handleAuth(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMsg(null);
    try {
      const resp =
        mode === "login"
          ? await loginUser({ email, password })
          : await registerUser({
              email,
              password,
              display_name: displayName || email.split("@")[0],
              diet,
              city,
              allergens,
              default_address: address || undefined,
              budget_inr: budget ? Number(budget) : undefined,
            });
      setToken(resp.access_token);
      setMsg(mode === "login" ? "Signed in." : "Account created.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not sign you in.");
    } finally {
      setBusy(false);
    }
  }

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    setBusy(true);
    setError(null);
    setMsg(null);
    try {
      await updateProfile(token, {
        display_name: displayName,
        diet,
        city,
        allergens,
        default_address: address,
        budget_inr: budget ? Number(budget) : undefined,
      });
      await refreshProfile();
      setMsg("Your details have been saved.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not save your changes.");
    } finally {
      setBusy(false);
    }
  }

  if (!token || !profile) {
    return (
      <div className="animate-rise-in mx-auto max-w-md space-y-6 py-4">
        <div className="flex flex-col items-center text-center">
          <BrandLogo size="lg" stacked />
          <h1 className="mt-3 text-2xl font-extrabold tracking-[-0.03em] text-graphite">
            {mode === "login" ? "Welcome back" : "Create your account"}
          </h1>
          <p className="mt-1.5 text-sm text-graphite-muted">
            Save your delivery address, dietary preferences, and order history.
          </p>
        </div>

        <GlassCard strong className="p-6">
          <div className="mb-5 flex rounded-full bg-pearl p-1 ring-1 ring-line">
            {(["login", "register"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`flex-1 rounded-full py-2 text-xs font-bold capitalize transition-all ${
                  mode === m ? "bg-brand text-white shadow-accent" : "text-graphite-muted"
                }`}
              >
                {m}
              </button>
            ))}
          </div>

          {error && (
            <div className="mb-4">
              <ErrorBanner message={error} />
            </div>
          )}

          <form onSubmit={handleAuth} className="space-y-4">
            {mode === "register" && (
              <input
                id="auth-display-name"
                name="display_name"
                type="text"
                autoComplete="name"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Your name"
                className="w-full rounded-xl border border-line bg-pearl px-4 py-3 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
              />
            )}
            <input
              id="auth-email"
              name="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Email address"
              className="w-full rounded-xl border border-line bg-pearl px-4 py-3 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
            />
            <input
              id="auth-password"
              name="password"
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password (min 8 chars)"
              className="w-full rounded-xl border border-line bg-pearl px-4 py-3 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
            />
            <GradientButton type="submit" disabled={busy} className="w-full py-3.5">
              {busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
            </GradientButton>
          </form>
        </GlassCard>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="animate-rise-in flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold tracking-[-0.03em] text-graphite">
            Your profile
          </h1>
          <p className="text-sm text-graphite-muted">{profile.email}</p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="btn-blush rounded-full px-4 py-2 text-xs font-bold"
        >
          Sign out
        </button>
      </div>

      {error && <ErrorBanner message={error} />}
      {msg && (
        <div className="animate-rise-in rounded-2xl border border-success/25 bg-emerald-50 px-4 py-3 text-sm font-semibold text-success">
          {msg}
        </div>
      )}

      <GlassCard strong className="p-6">
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="profile-name" className="text-xs font-bold text-graphite-muted">
                Name
              </label>
              <input
                id="profile-name"
                name="display_name"
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-line bg-pearl px-4 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
              />
            </div>
            <div>
              <label htmlFor="profile-city" className="text-xs font-bold text-graphite-muted">
                City
              </label>
              <select
                id="profile-city"
                name="city"
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="mt-1.5 w-full rounded-xl border border-line bg-pearl px-4 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
              >
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="profile-diet" className="text-xs font-bold text-graphite-muted">
                Dietary preference
              </label>
              <select
                id="profile-diet"
                name="diet"
                value={diet}
                onChange={(e) => setDiet(e.target.value as DietType)}
                className="mt-1.5 w-full rounded-xl border border-line bg-pearl px-4 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
              >
                {DIETS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="profile-budget" className="text-xs font-bold text-graphite-muted">
                Typical meal budget (₹)
              </label>
              <input
                id="profile-budget"
                name="budget_inr"
                type="number"
                min={1}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="tabular-nums mt-1.5 w-full rounded-xl border border-line bg-pearl px-4 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
              />
            </div>
          </div>

          <div>
            <label htmlFor="profile-address" className="text-xs font-bold text-graphite-muted">
              Delivery address
            </label>
            <input
              id="profile-address"
              name="default_address"
              type="text"
              autoComplete="street-address"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-line bg-pearl px-4 py-2.5 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35"
            />
          </div>

          <div>
            <p className="text-xs font-bold text-graphite-muted">Allergens to avoid</p>
            <div className="mt-2 flex flex-wrap gap-2">
              {ALLERGEN_OPTIONS.map((a) => {
                const active = allergens.includes(a);
                return (
                  <button
                    key={a}
                    type="button"
                    onClick={() => toggleAllergen(a)}
                    className={`rounded-full px-4 py-1.5 text-xs font-semibold capitalize transition ${
                      active
                        ? "bg-brand text-white"
                        : "border border-line bg-white text-graphite-muted hover:text-graphite"
                    }`}
                  >
                    {a.replace("_", " ")}
                  </button>
                );
              })}
            </div>
          </div>

          <GradientButton type="submit" disabled={busy}>
            {busy ? "Saving…" : "Save changes"}
          </GradientButton>
        </form>
      </GlassCard>

      <GlassCard className="p-6">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-graphite">Recent orders</h2>
          <Link href="/orders" className="text-xs font-bold text-brand hover:underline">
            View all →
          </Link>
        </div>
        {orders.length === 0 ? (
          <p className="mt-2 text-sm text-graphite-muted">No orders placed yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-line">
            {orders.slice(0, 5).map((o) => (
              <li key={o.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="tabular-nums font-bold text-graphite">
                    Order #{o.id.slice(0, 8).toUpperCase()} · ₹{o.total_inr}
                  </p>
                  <p className="text-xs capitalize text-graphite-muted">
                    {o.status.replaceAll("_", " ")}
                  </p>
                </div>
                <Link
                  href={`/orders/${o.id}`}
                  className="text-xs font-bold text-brand hover:underline"
                >
                  Track →
                </Link>
              </li>
            ))}
          </ul>
        )}
      </GlassCard>
    </div>
  );
}
