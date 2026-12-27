"use client";

import { BrandMark } from "@/components/ui/BrandLogo";
import { FoodImage } from "@/components/ui/FoodImage";
import { getCuisineImage } from "@/lib/images";

export function GenieMascotArt({
  size = "sm",
  thinking = false,
}: {
  size?: "xs" | "sm" | "md" | "lg";
  thinking?: boolean;
}) {
  const dim =
    size === "xs"
      ? "h-8 w-8"
      : size === "sm"
        ? "h-10 w-10"
        : size === "md"
          ? "h-14 w-14"
          : "h-20 w-20";

  return (
    <span className={`relative inline-flex shrink-0 items-center justify-center ${dim}`}>
      {thinking && (
        <span
          aria-hidden="true"
          className="absolute -inset-1 rounded-[14px] bg-brand/20 animate-ping"
        />
      )}
      <BrandMark size={size === "xs" || size === "sm" ? "sm" : "lg"} className="h-full w-full" />
    </span>
  );
}

export function CuisineVisualBanner({
  cuisine,
  seed = "",
  height = "h-44",
  label,
  title,
  badge,
  priority = false,
}: {
  cuisine?: string | null;
  seed?: string;
  height?: string;
  label?: string;
  title?: string;
  badge?: string;
  priority?: boolean;
}) {
  const src = getCuisineImage(cuisine, seed);
  return (
    <div className={`relative w-full overflow-hidden ${height}`}>
      <FoodImage
        src={src}
        alt={title ?? label ?? cuisine ?? "Food dish"}
        priority={priority}
        className="h-full w-full"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/50 via-black/10 to-black/15"
      />
      <div className="absolute inset-x-3 top-3 flex items-center justify-between gap-2">
        {label ? (
          <span className="rounded-full bg-white/95 px-2.5 py-1 text-[11px] font-bold text-graphite shadow-sm">
            {label}
          </span>
        ) : (
          <span />
        )}
        {badge && (
          <span className="tabular-nums inline-flex items-center gap-1 rounded-full bg-success px-2.5 py-1 text-[11px] font-bold text-white shadow-sm">
            {badge}
          </span>
        )}
      </div>
      {title && (
        <div className="absolute inset-x-3 bottom-3">
          <p className="truncate text-lg font-extrabold tracking-tight text-white drop-shadow-sm">
            {title}
          </p>
        </div>
      )}
    </div>
  );
}
