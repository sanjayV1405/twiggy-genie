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
    <section className="rounded-xl border border-neutral-200 bg-white p-6 shadow-sm">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wide text-neutral-500">
            Backend Status
          </h2>
          <p className="mt-1 text-xs text-neutral-400 break-all">{API_BASE_URL}/health</p>
        </div>

        {state.kind === "loading" && (
          <span className="rounded-full bg-neutral-100 px-3 py-1 text-xs font-medium text-neutral-600">
            Checking...
          </span>
        )}
        {state.kind === "ready" && (
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              state.data.status === "ok"
                ? "bg-emerald-50 text-emerald-700"
                : "bg-amber-50 text-amber-700"
            }`}
          >
            {state.data.status === "ok" ? "Healthy" : "Degraded"}
          </span>
        )}
        {state.kind === "error" && (
          <span className="rounded-full bg-red-50 px-3 py-1 text-xs font-medium text-red-700">
            Unreachable
          </span>
        )}
      </div>

      {state.kind === "ready" && (
        <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-neutral-100 pt-4 text-sm">
          <div>
            <dt className="text-neutral-500">Service</dt>
            <dd className="font-medium text-neutral-900">
              {state.data.service} v{state.data.version}
            </dd>
          </div>
          <div>
            <dt className="text-neutral-500">Environment</dt>
            <dd className="font-medium text-neutral-900">{state.data.environment}</dd>
          </div>
          <div>
            <dt className="text-neutral-500">Database</dt>
            <dd
              className={`font-medium ${
                state.data.database.status === "connected"
                  ? "text-emerald-700"
                  : "text-amber-700"
              }`}
            >
              {state.data.database.status}
            </dd>
          </div>
          <div>
            <dt className="text-neutral-500">Dialect</dt>
            <dd className="font-medium text-neutral-900">{state.data.database.dialect}</dd>
          </div>
        </dl>
      )}

      {state.kind === "error" && (
        <p className="mt-4 border-t border-neutral-100 pt-4 text-sm text-red-600">
          {state.message}. Start the FastAPI server and refresh this page.
        </p>
      )}
    </section>
  );
}
