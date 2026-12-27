"use client";

import { useEffect, useState } from "react";
import { API_BASE_URL, fetchBackendHealth } from "@/lib/api";
import type { HealthPayload } from "@/lib/types";

type State =
  | { kind: "loading" }
  | { kind: "ready"; data: HealthPayload }
  | { kind: "error"; message: string };

export function BackendHealthCard() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    let active = true;
    fetchBackendHealth()
      .then((data) => {
        if (active) setState({ kind: "ready", data });
      })
      .catch((err: unknown) => {
        if (!active) return;
        const message =
          err instanceof Error ? err.message : "Unable to reach backend API";
        setState({ kind: "error", message });
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <section className="surface-card rounded-2xl px-5 py-3.5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span
            className={`h-2.5 w-2.5 shrink-0 rounded-full ${
              state.kind === "loading"
                ? "animate-pulse bg-neutral-300"
                : state.kind === "ready" && state.data.status === "ok"
                  ? "bg-emerald-600"
                  : state.kind === "ready"
                    ? "bg-amber-500"
                    : "bg-rose-500"
            }`}
          />
          <span className="text-xs font-semibold text-graphite">
            {state.kind === "loading"
              ? "Checking API status…"
              : state.kind === "ready"
                ? `Live API ${state.data.status} · Database ${state.data.database.status}`
                : "Backend currently unreachable"}
          </span>
        </div>

        <span className="text-[11px] font-medium text-graphite-muted break-all">
          {API_BASE_URL}/health
        </span>
      </div>
    </section>
  );
}
