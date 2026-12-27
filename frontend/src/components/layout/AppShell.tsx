"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { BrandLogo } from "@/components/ui/BrandLogo";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";

function NavIcon({ name, active }: { name: string; active: boolean }) {
  const stroke = active ? "#C94B4B" : "currentColor";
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
  if (name === "orders") {
    return (
      <svg viewBox="0 0 24 24" className="h-[19px] w-[19px]" fill="none" stroke={stroke} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="5" y="3" width="14" height="18" rx="2.5" />
        <path d="M9 8h6M9 12h6M9 16h4" />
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
  { href: "/orders", label: "Orders", icon: "orders" },
  { href: "/profile", label: "Profile", icon: "profile" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { cart } = useCart();

  return (
    <div className="relative flex min-h-screen flex-col overflow-x-clip bg-pearl">
      {/* Clean sticky top bar */}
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
                  className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                    active
                      ? "bg-blush text-brand"
                      : "text-graphite-muted hover:bg-black/[0.03] hover:text-graphite"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="flex items-center gap-2">
            <Link
              href="/chat"
              className="btn-blush inline-flex items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-semibold transition active:scale-[0.97]"
            >
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8Z" />
              </svg>
              <span>Genie</span>
            </Link>

            <Link
              href="/cart"
              aria-label={`Cart with ${cart.item_count} items`}
              className="relative inline-flex h-10 items-center gap-1.5 rounded-full border border-line bg-white px-3.5 text-xs font-bold text-graphite transition hover:bg-pearl active:scale-[0.97]"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 text-graphite" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M6 7h12l-1 13H7L6 7Z" />
                <path d="M9 7a3 3 0 0 1 6 0" />
              </svg>
              <span className="hidden sm:inline">Cart</span>
              {cart.item_count > 0 && (
                <span className="tabular-nums inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-brand px-1.5 text-[10px] font-bold text-white">
                  {cart.item_count}
                </span>
              )}
            </Link>
          </div>
        </div>
      </header>

      {/* Main page content */}
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 pb-28 pt-6 sm:px-6 md:pb-14 md:pt-8">
        {children}
      </main>

      {/* Simple customer footer */}
      <footer className="hidden border-t border-line bg-white md:block">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-7 text-xs text-graphite-muted">
          <BrandLogo size="sm" showTagline />
          <div className="flex items-center gap-6 font-medium">
            <Link href="/" className="hover:text-graphite">
              Home
            </Link>
            <Link href="/restaurants" className="hover:text-graphite">
              Explore
            </Link>
            <Link href="/orders" className="hover:text-graphite">
              Orders
            </Link>
            <Link href="/chat" className="hover:text-graphite">
              Ask Genie
            </Link>
            <Link href="/profile" className="hover:text-graphite">
              Profile
            </Link>
          </div>
          <p className="text-[11px] text-graphite-muted">
            © {new Date().getFullYear()} Twiggy Genie
          </p>
        </div>
      </footer>

      {/* Mobile bottom navigation: Home, Explore, Orders, Profile */}
      <nav
        aria-label="Mobile navigation"
        className="glass-chrome fixed inset-x-0 bottom-0 z-40 flex items-center justify-around rounded-none border-x-0 border-b-0 border-t border-line px-2 py-2 md:hidden"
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
              className={`flex min-w-[64px] flex-col items-center gap-1 rounded-xl px-2 py-1 text-[10px] font-bold transition-colors ${
                active ? "text-brand" : "text-graphite-muted"
              }`}
            >
              <NavIcon name={item.icon} active={active} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
