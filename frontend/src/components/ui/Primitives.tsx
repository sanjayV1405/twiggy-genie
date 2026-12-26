import type { ReactNode } from "react";

export function GlassCard({
  children,
  className = "",
  strong = false,
}: {
  children: ReactNode;
  className?: string;
  strong?: boolean;
}) {
  return (
    <div
      className={`${strong ? "liquid-glass-strong" : "liquid-glass"} rounded-3xl ${className}`}
    >
      {children}
    </div>
  );
}

export function GradientButton({
  children,
  className = "",
  disabled = false,
  type = "button",
  onClick,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  type?: "button" | "submit" | "reset";
  onClick?: () => void;
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`accent-gradient inline-flex items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-semibold text-white shadow-accent transition-transform duration-150 hover:scale-[1.02] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 ${className}`}
    >
      {children}
    </button>
  );
}

export function DietBadge({
  vegType,
  jainFriendly = false,
}: {
  vegType: string;
  jainFriendly?: boolean;
}) {
  if (jainFriendly) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200/70">
        ● Jain
      </span>
    );
  }
  if (vegType === "veg") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 ring-1 ring-emerald-200/70">
        ● Veg
      </span>
    );
  }
  if (vegType === "egg") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800 ring-1 ring-amber-200/70">
        ● Egg
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-semibold text-rose-700 ring-1 ring-rose-200/70">
      ● Non-Veg
    </span>
  );
}

export function AllergenChip({ name }: { name: string }) {
  return (
    <span className="inline-flex items-center rounded-full bg-amber-50/90 px-2 py-0.5 text-[11px] font-medium text-amber-900 ring-1 ring-amber-200/70">
      Contains: {name.replace("_", " ")}
    </span>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3 text-sm text-rose-800"
    >
      {message}
    </div>
  );
}

export function LoadingSkeleton({ className = "h-24 w-full" }: { className?: string }) {
  return (
    <div
      className={`animate-pulse rounded-3xl bg-white/60 ring-1 ring-white/70 ${className}`}
    />
  );
}
