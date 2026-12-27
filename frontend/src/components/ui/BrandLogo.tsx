import Image from "next/image";

/**
 * Official Twiggy Genie brand identity.
 * Uses the provided logo & standalone emblem preserving original proportions, colors, and typography.
 */
export function BrandMark({
  size = "md",
  className = "",
}: {
  size?: "sm" | "md" | "lg";
  className?: string;
}) {
  const dim =
    size === "sm" ? "h-8 w-8" : size === "lg" ? "h-14 w-14" : "h-10 w-10";
  return (
    <span className={`relative inline-flex shrink-0 items-center justify-center ${dim} ${className}`}>
      <Image
        src="/images/twiggy-genie-emblem.png"
        alt="Twiggy Genie"
        width={64}
        height={64}
        priority
        className="h-full w-full object-contain"
      />
    </span>
  );
}

export function BrandLogo({
  size = "md",
  showTagline = false,
  stacked = false,
}: {
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
  stacked?: boolean;
}) {
  if (stacked) {
    const w = size === "lg" ? 180 : size === "sm" ? 104 : 136;
    const h = Math.round(w * (696 / 900));
    return (
      <span className="inline-flex flex-col items-center gap-1">
        <Image
          src="/images/twiggy-genie-logo.png"
          alt="Twiggy Genie"
          width={w}
          height={h}
          priority
          className="h-auto object-contain"
          style={{ width: w, height: "auto" }}
        />
        {showTagline && (
          <span className="text-[11px] font-medium text-graphite-muted">
            Fresh food, effortlessly ordered
          </span>
        )}
      </span>
    );
  }

  // Compact horizontal navbar / footer lockup: standalone emblem + matching serif wordmark
  const markSize = size === "sm" ? "sm" : size === "lg" ? "lg" : "md";
  return (
    <span className="inline-flex items-center gap-2">
      <BrandMark size={markSize} />
      <span className="flex flex-col leading-none">
        <span
          className={`font-serif font-extrabold tracking-[-0.02em] text-[#1E1E1E] ${
            size === "lg" ? "text-xl" : size === "sm" ? "text-sm" : "text-[17px]"
          }`}
        >
          Twiggy <span className="text-brand">Genie</span>
        </span>
        {showTagline && (
          <span className="mt-0.5 text-[10px] font-medium text-graphite-muted">
            Fresh food, effortlessly ordered
          </span>
        )}
      </span>
    </span>
  );
}
