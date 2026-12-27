/**
 * Canonical Twiggy Genie brand mark & wordmark — Signature Red (#C94B4B).
 */
export function BrandMark({
  size = "md",
  className = "",
}: {
  size?: "sm" | "md" | "lg";
  className?: string;
}) {
  const dim =
    size === "sm"
      ? "h-8 w-8 rounded-[10px]"
      : size === "lg"
        ? "h-12 w-12 rounded-2xl"
        : "h-9 w-9 rounded-[12px]";
  return (
    <span
      className={`inline-flex shrink-0 items-center justify-center bg-brand shadow-[0_6px_14px_-5px_rgba(201,75,75,0.45)] ${dim} ${className}`}
      aria-hidden="true"
    >
      <svg viewBox="0 0 64 64" className="h-[78%] w-[78%]" fill="none">
        <path d="M15 43c0-9.6 7.6-17 17-17s17 7.4 17 17H15z" fill="#FFFFFF" />
        <rect x="11" y="45.5" width="42" height="5" rx="2.5" fill="#FFFFFF" />
        <path
          d="M32 8l2.2 5.9L40 16l-5.8 2.1L32 24l-2.2-5.9L24 16l5.8-2.1z"
          fill="#FFFFFF"
        />
      </svg>
    </span>
  );
}

export function BrandLogo({
  size = "md",
  showTagline = false,
}: {
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
}) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <BrandMark size={size} />
      <span className="flex flex-col leading-none">
        <span
          className={`font-extrabold tracking-[-0.03em] text-graphite ${
            size === "lg" ? "text-xl" : size === "sm" ? "text-sm" : "text-[16px]"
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
