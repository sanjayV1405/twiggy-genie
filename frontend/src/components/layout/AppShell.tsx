"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";

function NavIcon({ name, active }: { name: string; active: boolean }) {
  const stroke = active ? "#EE4D2D" : "currentColor";
  if (name === "home") {
    return (
      <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M3 10.5 12 3l9 7.5" />
        <path d="M5 9.5V20h14V9.5" />
      </svg>
    );
  }
  if (name === "explore") {
    return (
      <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
    );
  }
  if (name === "genie") {
    return (
      <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z" />
      </svg>
    );
  }
  if (name === "cart") {
    return (
      <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M6 7h12l-1 13H7L6 7Z" />
        <path d="M9 7a3 3 0 0 1 6 0" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 20c1.5-4 5-6 8-6s6.5 2 8 6" />
    </svg>
  );
}

const NAV_ITEMS = [
  { href: "/", label: "Home", icon: "home" },
  { href: "/restaurants", label: "Explore", icon: "explore" },
  { href: "/chat", label: "Genie", icon: "genie" },
  { href: "/cart", label: "Cart", icon: "cart" },
  { href: "/profile", label: "Profile", icon: "profile" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { cart } = useCart();
  const { profile } = useAuth();

  return (
    <div className="relative flex min-h-screen flex-col overflow-x-clip bg-pearl">
      {/* Clean sticky floating top bar (reserved glass chrome) */}
      <header className="sticky top-0 z-40 px-0 md:px-6 md:pt-3">
        <div className="glass-chrome mx-auto flex h-16 max-w-6xl items-center justify-between gap-4 border-x-0 border-t-0 px-4 sm:px-6 md:rounded-full md:border">
          <Link href="/" className="shrink-0">
            <BrandLogo size="md" />
          </Link>

          <nav
            aria-label="Primary navigation"
            className="hidden items-center gap-1 md:flex"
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
                  className={`relative inline-flex items-center gap-1.5 rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                    active
                      ? "bg-orange-50 text-[#EE4D2D]"
                      : "text-graphite-muted hover:bg-black/[0.04] hover:text-graphite"
                  }`}
                >
                  <span>{item.label}</span>
                  {item.href === "/cart" && cart.item_count > 0 && (
                    <span className="tabular-nums inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-[#EE4D2D] px-1.5 text-[11px] font-bold text-white">
                      {cart.item_count}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-2.5">
            <Link
              href="/chat"
              className="hidden items-center gap-1.5 rounded-full bg-orange-50 px-3.5 py-2 text-xs font-bold text-[#EE4D2D] ring-1 ring-orange-200/70 transition hover:bg-orange-100 sm:inline-flex md:hidden"
            >
              Ask Genie
            </Link>
            <Link
              href="/profile"
              className="inline-flex items-center gap-2 rounded-full border border-black/[0.08] bg-white px-3.5 py-2 text-xs font-semibold text-graphite transition hover:bg-neutral-50"
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  profile ? "bg-emerald-600" : "bg-amber-400"
                }`}
              />
              {profile ? (
                <span className="max-w-[130px] truncate">
                  {profile.display_name}
                </span>
              ) : (
                "Sign in"
              )}
            </Link>
          </div>
        </div>
      </header>

      {/* Main page content */}
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-24 pt-6 sm:px-6 md:pb-14 md:pt-8">
        {children}
      </main>

      {/* Clean minimal footer */}
      <footer className="hidden border-t border-black/[0.06] bg-white md:block">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-7 text-xs text-graphite-muted">
          <BrandLogo size="sm" showTagline />
          <div className="flex items-center gap-5 font-medium">
            <Link href="/restaurants" className="hover:text-graphite">
              Explore
            </Link>
            <Link href="/chat" className="hover:text-graphite">
              Genie AI
            </Link>
            <Link href="/cart" className="hover:text-graphite">
              Cart
            </Link>
            <Link href="/profile" className="hover:text-graphite">
              Profile &amp; Orders
            </Link>
          </div>
          <p className="text-[11px] text-graphite-muted/80">
            Explicit confirmation mandatory · Estimated ETAs marked honestly
          </p>
        </div>
      </footer>

      {/* Mobile bottom tab bar */}
      <nav
        aria-label="Mobile navigation"
        className="glass-chrome fixed inset-x-0 bottom-0 z-40 flex items-center justify-around rounded-none border-x-0 border-b-0 border-t border-black/[0.08] px-1 py-2 md:hidden"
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
              className={`relative flex min-w-[58px] flex-col items-center gap-1 rounded-xl px-2 py-1 text-[10px] font-bold transition-colors ${
                active ? "text-[#EE4D2D]" : "text-graphite-muted"
              }`}
            >
              <NavIcon name={item.icon} active={active} />
              <span>{item.label}</span>
              {item.href === "/cart" && cart.item_count > 0 && (
                <span className="tabular-nums absolute right-1.5 top-0 flex h-4 min-w-4 items-center justify-center rounded-full bg-[#EE4D2D] px-1 text-[9px] font-extrabold text-white">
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
