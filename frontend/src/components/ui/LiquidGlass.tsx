"use client";

import type { ReactNode } from "react";

export function GlassButton({
  children,
  className = "",
  disabled = false,
  type = "button",
  onClick,
  ariaLabel,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  type?: "button" | "submit" | "reset";
  onClick?: () => void;
  ariaLabel?: string;
}) {
  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      aria-label={ariaLabel}
      className={`btn-blush ease-spring inline-flex items-center justify-center gap-2 rounded-full px-5 py-2.5 text-sm font-semibold transition-[transform,background-color] duration-150 active:scale-[0.97] disabled:pointer-events-none disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/55 focus-visible:ring-offset-2 ${className}`}
    >
      {children}
    </button>
  );
}

export function GlassIconButton({
  children,
  className = "",
  disabled = false,
  onClick,
  ariaLabel,
}: {
  children: ReactNode;
  className?: string;
  disabled?: boolean;
  onClick?: () => void;
  ariaLabel: string;
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      aria-label={ariaLabel}
      className={`glass-chrome glass-specular ease-spring inline-flex h-10 w-10 items-center justify-center rounded-full text-graphite transition-[transform,background-color] duration-150 hover:bg-white active:scale-[0.94] disabled:pointer-events-none disabled:opacity-45 focus:outline-none focus-visible:ring-2 focus-visible:ring-brand/55 ${className}`}
    >
      {children}
    </button>
  );
}

export function CeramicPlate({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`ceramic-plate relative overflow-hidden rounded-full p-1.5 transition-transform duration-200 ease-spring group-hover:-translate-y-1 ${className}`}
    >
      <div className="relative h-full w-full overflow-hidden rounded-full">
        {children}
      </div>
    </div>
  );
}

export function OfflineStateCard({
  title = "Couldn't load restaurants right now",
  message = "Please check your connection and try again in a moment.",
  onRetry,
  action,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
  action?: ReactNode;
}) {
  return (
    <div
      role="alert"
      className="surface-card flex flex-col items-center rounded-[18px] px-6 py-10 text-center"
    >
      <span className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-blush text-lg font-bold text-brand">
        !
      </span>
      <h2 className="mt-4 text-lg font-extrabold tracking-tight text-graphite">
        {title}
      </h2>
      <p className="mt-1.5 max-w-md text-sm text-graphite-muted">{message}</p>
      <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            className="btn-primary rounded-full px-5 py-2.5 text-xs font-bold transition active:scale-[0.97]"
          >
            Try again
          </button>
        )}
        {action}
      </div>
    </div>
  );
}
