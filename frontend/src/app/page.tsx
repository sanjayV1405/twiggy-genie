import Link from "next/link";
import { BackendHealthCard } from "@/components/BackendHealthCard";
import { GlassCard, GradientButton } from "@/components/ui/Primitives";
import { GenieMascotArt } from "@/components/ui/Visuals";

const QUICK_PROMPTS = [
  "Veg food under ₹300 in Bengaluru",
  "Jain gluten-free options in Delhi",
  "South Indian breakfast near me",
];

export default function HomePage() {
  return (
    <div className="space-y-10 py-4 md:py-10">
      <section className="grid items-center gap-8 md:grid-cols-2">
        <div className="space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/75 px-3.5 py-1.5 text-xs font-semibold text-indigo-700 ring-1 ring-indigo-100 backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            AI Food Companion · Safe & Verified
          </div>

          <h1 className="text-4xl font-extrabold leading-tight tracking-tight text-ink sm:text-5xl">
            Order smarter with{" "}
            <span className="accent-text">Twiggy Genie</span>
          </h1>

          <p className="max-w-lg text-base leading-relaxed text-ink-muted">
            Chat naturally to discover restaurants, check dietary and allergen
            rules automatically, and place orders only after your explicit
            confirmation.
          </p>

          <div className="flex flex-wrap items-center gap-3">
            <Link href="/chat">
              <GradientButton className="px-7 py-3.5 text-base">
                Start Ordering →
              </GradientButton>
            </Link>
            <Link
              href="/restaurants"
              className="liquid-glass inline-flex items-center gap-2 rounded-full px-6 py-3.5 text-sm font-semibold text-ink transition hover:bg-white/90"
            >
              Discover Restaurants
            </Link>
          </div>

          <div className="flex flex-wrap gap-2 pt-2">
            {QUICK_PROMPTS.map((prompt) => (
              <Link
                key={prompt}
                href={`/chat?q=${encodeURIComponent(prompt)}`}
                className="rounded-full bg-white/65 px-3.5 py-1.5 text-xs font-medium text-ink-muted ring-1 ring-white/80 backdrop-blur-md transition hover:bg-white hover:text-indigo-700"
              >
                “{prompt}”
              </Link>
            ))}
          </div>
        </div>

        <GlassCard strong className="relative flex flex-col items-center justify-center p-8 sm:p-10">
          <GenieMascotArt size="lg" />
          <div className="mt-4 text-center">
            <p className="text-sm font-bold text-ink">Chat · Discover · Order</p>
            <p className="mt-1 text-xs text-ink-muted">
              Smart recommendations backed by deterministic safety checks
            </p>
          </div>
        </GlassCard>
      </section>

      <section className="grid gap-4 sm:grid-cols-3">
        {[
          {
            title: "Deterministic Safety",
            desc: "Dietary and allergen restrictions enforced on the server, never guessed by an AI model.",
            icon: "🛡️",
          },
          {
            title: "Official MCP Tools",
            desc: "Every search, menu lookup, cart edit, and order action executes through verified MCP tools.",
            icon: "⚡",
          },
          {
            title: "Explicit Confirmation",
            desc: "No automatic orders ever. Totals above ₹2,000 require two separate explicit confirmations.",
            icon: "✓",
          },
        ].map((item) => (
          <GlassCard key={item.title} className="p-6">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-indigo-50 text-lg">
              {item.icon}
            </div>
            <h2 className="mt-4 text-base font-bold text-ink">{item.title}</h2>
            <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">
              {item.desc}
            </p>
          </GlassCard>
        ))}
      </section>

      <BackendHealthCard />
    </div>
  );
}
