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
      } rounded-[18px] ${className}`}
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
  variant = "red",
  onClick,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  type?: "button" | "submit" | "reset";
  variant?: "red" | "coral" | "mint" | "ink" | "blush";
  onClick?: () => void;
}) {
  const tone =
    variant === "mint"
      ? "bg-success text-white shadow-mint hover:brightness-95"
      : variant === "ink"
        ? "bg-graphite text-white hover:bg-neutral-800"
        : variant === "blush"
          ? "btn-blush"
          : "btn-primary";

  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`${tone} ease-spring inline-flex items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-semibold transition-[transform,background-color,box-shadow] duration-150 active:scale-[0.97] disabled:pointer-events-none disabled:opacity-45 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/55 focus-visible:ring-offset-2 ${className}`}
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
      <span className="inline-flex items-center gap-1.5 rounded-md border border-success/30 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-success">
        <span className="h-1.5 w-1.5 rounded-full bg-success" />
        Jain
      </span>
    );
  }
  if (vegType === "veg") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-success/30 bg-emerald-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-success">
        <span className="h-1.5 w-1.5 rounded-full bg-success" />
        Veg
      </span>
    );
  }
  if (vegType === "egg") {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-md border border-amber-500/35 bg-amber-50 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-amber-800">
        <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
        Egg
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-md border border-brand/30 bg-blush px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-brand-deep">
      <span className="h-1.5 w-1.5 rounded-full bg-brand" />
      Non-Veg
    </span>
  );
}

export function AllergenChip({ name }: { name: string }) {
  return (
    <span className="inline-flex items-center rounded-md border border-line bg-pearl px-2 py-0.5 text-[10px] font-semibold text-graphite-muted">
      Contains {name.replaceAll("_", " ")}
    </span>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-2xl border border-brand/25 bg-blush px-4 py-3 text-sm text-brand-deep"
    >
      <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-white text-xs font-bold text-brand">
        !
      </span>
      <span>{message}</span>
    </div>
  );
}

export function LoadingSkeleton({ className = "h-24 w-full" }: { className?: string }) {
  return <div className={`thinking-shimmer rounded-[18px] ${className}`} />;
}
