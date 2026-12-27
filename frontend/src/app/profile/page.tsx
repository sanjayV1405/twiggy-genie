"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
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
      setError(err instanceof Error ? err.message : "Authentication failed.");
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
      setMsg("Preferences saved.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    } finally {
      setBusy(false);
    }
  }

  if (!token || !profile) {
    return (
      <div className="animate-rise-in mx-auto max-w-md space-y-6 py-4">
        <div className="text-center">
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-mint">
            Account &amp; Safety Profile
          </p>
          <h1 className="mt-1.5 text-3xl font-extrabold tracking-[-0.03em] text-ink">
            {mode === "login" ? "Welcome back" : "Create your profile"}
          </h1>
          <p className="mt-1.5 text-sm text-ink-muted">
            Your diet, allergens, and budget are enforced securely on the server.
          </p>
        </div>

        <GlassCard strong className="p-6">
          <div className="mb-5 flex rounded-full bg-black/[0.04] p-1">
            {(["login", "register"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`flex-1 rounded-full py-2 text-xs font-bold capitalize transition-all ${
                  mode === m ? "bg-ink text-white shadow-glass-hover" : "text-ink-muted"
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
                placeholder="Display name"
                className="w-full rounded-2xl bg-white/95 px-4 py-3 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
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
              className="w-full rounded-2xl bg-white/95 px-4 py-3 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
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
              className="w-full rounded-2xl bg-white/95 px-4 py-3 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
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
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-mint">
            Personalized Safety
          </p>
          <h1 className="mt-1 text-3xl font-extrabold tracking-[-0.03em] text-ink">
            Profile &amp; Preferences
          </h1>
          <p className="text-sm text-ink-muted">{profile.email}</p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="rounded-full bg-white/85 px-4 py-2 text-xs font-bold text-rose-600 ring-1 ring-rose-200 transition hover:bg-rose-50"
        >
          Sign out
        </button>
      </div>

      {error && <ErrorBanner message={error} />}
      {msg && (
        <div className="animate-rise-in rounded-2xl bg-emerald-50/90 px-4 py-3 text-sm font-semibold text-emerald-800 ring-1 ring-emerald-200/80">
          {msg}
        </div>
      )}

      <GlassCard strong className="p-6">
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
                Display Name
              </label>
              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                className="mt-1.5 w-full rounded-2xl bg-white/95 px-4 py-2.5 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
              />
            </div>
            <div>
              <label className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
                City
              </label>
              <select
                value={city}
                onChange={(e) => setCity(e.target.value)}
                className="mt-1.5 w-full rounded-2xl bg-white/95 px-4 py-2.5 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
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
              <label className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
                Diet
              </label>
              <select
                value={diet}
                onChange={(e) => setDiet(e.target.value as DietType)}
                className="mt-1.5 w-full rounded-2xl bg-white/95 px-4 py-2.5 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
              >
                {DIETS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
                Budget (INR)
              </label>
              <input
                type="number"
                min={1}
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                className="tabular-nums mt-1.5 w-full rounded-2xl bg-white/95 px-4 py-2.5 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
              />
            </div>
          </div>

          <div>
            <label className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
              Default Address
            </label>
            <input
              type="text"
              value={address}
              onChange={(e) => setAddress(e.target.value)}
              className="mt-1.5 w-full rounded-2xl bg-white/95 px-4 py-2.5 text-sm font-medium text-ink ring-1 ring-black/[0.08] focus:outline-none focus:ring-2 focus:ring-coral/45"
            />
          </div>

          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-ink-muted">
              Declared Allergens
            </p>
            <div className="mt-2 flex flex-wrap gap-2">
              {ALLERGEN_OPTIONS.map((a) => {
                const active = allergens.includes(a);
                return (
                  <button
                    key={a}
                    type="button"
                    onClick={() => toggleAllergen(a)}
                    className={`rounded-full px-4 py-1.5 text-xs font-semibold capitalize transition-all ${
                      active
                        ? "accent-gradient text-white shadow-accent"
                        : "liquid-pill text-ink-muted hover:bg-white hover:text-ink"
                    }`}
                  >
                    {a.replace("_", " ")}
                  </button>
                );
              })}
            </div>
          </div>

          <GradientButton type="submit" disabled={busy} variant="mint">
            {busy ? "Saving…" : "Save Preferences"}
          </GradientButton>
        </form>
      </GlassCard>

      <GlassCard className="p-6">
        <h2 className="text-sm font-extrabold uppercase tracking-[0.14em] text-ink-muted">
          Recent Orders
        </h2>
        {orders.length === 0 ? (
          <p className="mt-2 text-sm text-ink-muted">No orders placed yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-black/[0.06]">
            {orders.map((o) => (
              <li key={o.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="tabular-nums font-bold text-ink">
                    Order #{o.id.slice(0, 8).toUpperCase()} · ₹{o.total_inr}
                  </p>
                  <p className="text-xs capitalize text-ink-muted">
                    {o.status.replaceAll("_", " ")}
                  </p>
                </div>
                <Link
                  href={`/orders/${o.id}`}
                  className="text-xs font-bold text-coral hover:underline"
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
