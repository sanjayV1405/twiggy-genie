"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";

const NAV_ITEMS = [
  { href: "/", label: "Home", icon: "✦" },
  { href: "/chat", label: "Genie", icon: "◈" },
  { href: "/restaurants", label: "Explore", icon: "◎" },
  { href: "/cart", label: "Cart", icon: "▤" },
  { href: "/profile", label: "Profile", icon: "◉" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { cart } = useCart();
  const { profile } = useAuth();

  return (
    <div className="relative min-h-screen overflow-x-clip">
      {/* Subtle drifting ambient orbs for liquid-glass depth */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
      >
        <div className="animate-pulse-soft absolute -top-24 -left-24 h-80 w-80 rounded-full bg-indigo-200/45 blur-3xl" />
        <div className="animate-pulse-soft absolute top-1/3 -right-28 h-96 w-96 rounded-full bg-purple-200/40 blur-3xl" />
        <div className="animate-pulse-soft absolute bottom-0 left-1/3 h-80 w-80 rounded-full bg-sky-200/35 blur-3xl" />
      </div>

      {/* Desktop floating top navigation */}
      <header className="sticky top-0 z-40 hidden px-6 pt-4 md:block">
        <nav
          aria-label="Primary navigation"
          className="liquid-glass-strong mx-auto flex max-w-6xl items-center justify-between rounded-full px-5 py-2.5"
        >
          <Link href="/" className="flex items-center gap-2.5">
            <span className="accent-gradient flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold text-white shadow-accent">
              ✦
            </span>
            <span className="text-base font-bold tracking-tight text-ink">
              Twiggy <span className="accent-text">Genie</span>
            </span>
          </Link>

          <div className="flex items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`relative rounded-full px-4 py-2 text-sm font-medium transition-all ${
                    active
                      ? "accent-gradient text-white shadow-accent"
                      : "text-ink-muted hover:bg-white/70 hover:text-ink"
                  }`}
                >
                  {item.label}
                  {item.href === "/cart" && cart.item_count > 0 && (
                    <span className="ml-1.5 inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-white/95 px-1 text-[11px] font-bold text-indigo-700">
                      {cart.item_count}
                    </span>
                  )}
                </Link>
              );
            })}
          </div>

          <Link
            href="/profile"
            className="rounded-full bg-white/80 px-3.5 py-1.5 text-xs font-semibold text-ink ring-1 ring-indigo-100 transition hover:bg-white"
          >
            {profile ? `${profile.display_name} · ${profile.diet}` : "Sign in"}
          </Link>
        </nav>
      </header>

      {/* Main page content */}
      <div className="mx-auto max-w-6xl px-4 pb-28 pt-4 sm:px-6 md:pb-12 md:pt-6">
        {children}
      </div>

      {/* Mobile iOS-style floating bottom tab bar */}
      <nav
        aria-label="Mobile navigation"
        className="liquid-glass-strong fixed inset-x-4 bottom-4 z-40 flex items-center justify-around rounded-full px-2 py-2 md:hidden"
      >
        {NAV_ITEMS.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`relative flex flex-col items-center rounded-full px-3.5 py-1.5 text-[11px] font-semibold transition ${
                active ? "accent-gradient text-white shadow-accent" : "text-ink-muted"
              }`}
            >
              <span className="text-sm leading-none">{item.icon}</span>
              <span className="mt-1">{item.label}</span>
              {item.href === "/cart" && cart.item_count > 0 && (
                <span className="absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-indigo-600 px-1 text-[10px] font-bold text-white">
                  {cart.item_count}
                </span>
              )}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
