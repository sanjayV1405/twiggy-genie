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
      className={`${
        strong ? "liquid-glass-strong" : "surface-card"
      } rounded-[20px] ${className}`}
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
  variant = "coral",
  onClick,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  type?: "button" | "submit" | "reset";
  variant?: "coral" | "mint" | "ink";
  onClick?: () => void;
}) {
  const tone =
    variant === "mint"
      ? "accent-mint text-white shadow-mint"
      : variant === "ink"
        ? "bg-graphite text-white hover:bg-neutral-800"
        : "accent-gradient text-white shadow-accent";

  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`${tone} ease-spring inline-flex items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-semibold transition-all duration-150 hover:brightness-[1.04] active:scale-[0.98] disabled:pointer-events-none disabled:opacity-45 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#EE4D2D]/60 focus-visible:ring-offset-2 ${className}`}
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
      <span className="inline-flex items-center gap-1.5 rounded-md border border-emerald-600/30 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-emerald-800">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
        Jain
      </span>
    );
  }
  if (vegType === "veg") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-emerald-600/30 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-emerald-800">
        <span className="h-1.5 w-1.5 rounded-full bg-emerald-600" />
        Veg
      </span>
    );
  }
  if (vegType === "egg") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/40 bg-amber-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-800">
        <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
        Egg
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-rose-500/35 bg-rose-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-rose-700">
      <span className="h-1.5 w-1.5 rounded-full bg-rose-600" />
      Non-Veg
    </span>
  );
}

export function AllergenChip({ name }: { name: string }) {
  return (
    <span className="inline-flex items-center rounded-md bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-900 ring-1 ring-amber-200/80">
      Contains {name.replaceAll("_", " ")}
    </span>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
    >
      <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-rose-100 text-xs font-bold text-rose-700">
        !
      </span>
      <span>{message}</span>
    </div>
  );
}

export function LoadingSkeleton({ className = "h-24 w-full" }: { className?: string }) {
  return <div className={`thinking-shimmer rounded-[20px] ${className}`} />;
}
