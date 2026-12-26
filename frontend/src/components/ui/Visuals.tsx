/**
 * Bespoke CSS/SVG liquid-glass Genie mascot & editorial cuisine art.
 * Provides crisp, zero-broken-asset visuals without using static reference collages.
 */
export function GenieMascotArt({ size = "lg" }: { size?: "sm" | "md" | "lg" }) {
  const dim =
    size === "sm"
      ? "h-10 w-10"
      : size === "md"
        ? "h-24 w-24"
        : "h-64 w-64 sm:h-72 sm:w-72";

  return (
    <div
      className={`relative flex items-center justify-center ${dim} ${
        size === "lg" ? "animate-float-slow" : ""
      }`}
    >
      {/* Ambient halo */}
      <div
        aria-hidden="true"
        className="absolute inset-2 rounded-full bg-gradient-to-tr from-sky-300/40 via-indigo-300/45 to-purple-300/45 blur-xl"
      />
      <svg
        viewBox="0 0 200 200"
        className="relative h-full w-full drop-shadow-[0_18px_32px_rgba(99,102,241,0.28)]"
        role="img"
        aria-label="Twiggy Genie chef mascot"
      >
        <defs>
          <linearGradient id="genieBody" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor="#E0E7FF" />
          </linearGradient>
          <linearGradient id="genieCape" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#818CF8" />
            <stop offset="100%" stopColor="#7C3AED" />
          </linearGradient>
          <linearGradient id="genieVisor" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#0F172A" />
            <stop offset="100%" stopColor="#1E293B" />
          </linearGradient>
          <linearGradient id="cloche" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#E2E8F0" />
            <stop offset="50%" stopColor="#FFFFFF" />
            <stop offset="100%" stopColor="#CBD5E1" />
          </linearGradient>
        </defs>
        {/* Flowing cape */}
        <path
          d="M65 112 C42 130, 36 160, 58 178 C78 168, 92 162, 100 170 C108 162, 122 168, 142 178 C164 160, 158 130, 135 112 Z"
          fill="url(#genieCape)"
          opacity="0.92"
        />
        {/* Floating tail wisp */}
        <path
          d="M84 150 C82 174, 100 186, 114 176 C120 166, 118 152, 116 146 Z"
          fill="url(#genieBody)"
        />
        {/* Body */}
        <ellipse cx="100" cy="132" rx="34" ry="30" fill="url(#genieBody)" />
        {/* Head */}
        <rect x="62" y="64" width="76" height="58" rx="28" fill="url(#genieBody)" />
        {/* Headphones */}
        <rect x="52" y="80" width="12" height="24" rx="6" fill="url(#genieCape)" />
        <rect x="136" y="80" width="12" height="24" rx="6" fill="url(#genieCape)" />
        {/* Visor */}
        <rect x="72" y="76" width="56" height="32" rx="16" fill="url(#genieVisor)" />
        {/* Smiling glowing eyes */}
        <path
          d="M84 93 Q90 85 96 93"
          fill="none"
          stroke="#38BDF8"
          strokeWidth="4.2"
          strokeLinecap="round"
        />
        <path
          d="M104 93 Q110 85 116 93"
          fill="none"
          stroke="#38BDF8"
          strokeWidth="4.2"
          strokeLinecap="round"
        />
        {/* Chef hat */}
        <path
          d="M72 68 C62 56, 70 40, 84 44 C88 30, 112 30, 116 44 C130 40, 138 56, 128 68 Z"
          fill="#FFFFFF"
          stroke="#E0E7FF"
          strokeWidth="2"
        />
        <rect x="74" y="61" width="52" height="10" rx="5" fill="#F8FAFC" />
        {/* Serving cloche */}
        <ellipse cx="144" cy="128" rx="24" ry="6" fill="#CBD5E1" />
        <path
          d="M124 126 C124 108, 164 108, 164 126 Z"
          fill="url(#cloche)"
          stroke="#FFFFFF"
          strokeWidth="1.5"
        />
        <circle cx="144" cy="108" r="4" fill="#94A3B8" />
        {/* Sparkles */}
        <path
          d="M36 62 L39 70 L47 73 L39 76 L36 84 L33 76 L25 73 L33 70 Z"
          fill="#A78BFA"
          opacity="0.9"
        />
        <path
          d="M162 48 L164 54 L170 56 L164 58 L162 64 L160 58 L154 56 L160 54 Z"
          fill="#38BDF8"
          opacity="0.9"
        />
      </svg>
    </div>
  );
}

const CUISINE_STYLES: Record<string, { gradient: string; glyph: string }> = {
  "south indian": { gradient: "from-amber-200/80 via-orange-100 to-rose-100", glyph: "🥘" },
  "north indian": { gradient: "from-orange-200/80 via-amber-100 to-yellow-50", glyph: "🍛" },
  biryani: { gradient: "from-amber-300/70 via-orange-100 to-amber-50", glyph: "🍚" },
  chinese: { gradient: "from-rose-200/75 via-orange-100 to-amber-50", glyph: "🥢" },
  desserts: { gradient: "from-pink-200/80 via-purple-100 to-indigo-50", glyph: "🍨" },
  healthy: { gradient: "from-emerald-200/75 via-teal-100 to-sky-50", glyph: "🥗" },
  seafood: { gradient: "from-sky-200/80 via-cyan-100 to-indigo-50", glyph: "🦐" },
  "street food": { gradient: "from-yellow-200/80 via-orange-100 to-rose-50", glyph: "🌮" },
};

export function CuisineVisualBanner({
  cuisine,
  height = "h-36",
  label,
}: {
  cuisine?: string | null;
  height?: string;
  label?: string;
}) {
  const key = (cuisine ?? "").toLowerCase();
  const style = CUISINE_STYLES[key] ?? {
    gradient: "from-indigo-100 via-purple-50 to-sky-100",
    glyph: "🍽️",
  };
  return (
    <div
      className={`relative flex w-full items-center justify-center overflow-hidden bg-gradient-to-br ${style.gradient} ${height}`}
    >
      <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-white/40 blur-xl" />
      <div className="absolute -bottom-6 -left-6 h-24 w-24 rounded-full bg-white/35 blur-xl" />
      <span
        aria-hidden="true"
        className="relative text-5xl drop-shadow-sm transition-transform duration-300 group-hover:scale-110"
      >
        {style.glyph}
      </span>
      {label && (
        <span className="absolute bottom-3 left-3 rounded-full bg-white/80 px-3 py-1 text-[11px] font-semibold text-ink backdrop-blur-md">
          {label}
        </span>
      )}
    </div>
  );
}
