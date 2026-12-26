"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ErrorBanner, GlassCard, GradientButton, LoadingSkeleton } from "@/components/ui/Primitives";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import {
  confirmOrderFirst,
  confirmOrderSecond,
  issueConfirmation,
  placeOrder,
  previewOrder,
} from "@/lib/api";
import type {
  ConfirmationIssueResponse,
  ConfirmationStatusResponse,
  OrderPreviewResponse,
} from "@/lib/types";

export default function CheckoutPage() {
  const router = useRouter();
  const { token, profile } = useAuth();
  const { refreshCart } = useCart();

  const [preview, setPreview] = useState<OrderPreviewResponse | null>(null);
  const [address, setAddress] = useState("");
  const [issued, setIssued] = useState<ConfirmationIssueResponse | null>(null);
  const [confStatus, setConfStatus] = useState<ConfirmationStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (profile?.default_address && !address) {
      setAddress(profile.default_address);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.default_address]);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    setLoading(true);
    previewOrder(token)
      .then((res) => setPreview(res))
      .catch((err: unknown) =>
        setError(err instanceof Error ? err.message : "Failed to load preview.")
      )
      .finally(() => setLoading(false));
  }, [token]);

  async function handleIssue() {
    if (!token) return;
    if (address.trim().length < 3) {
      setError("Please enter a delivery address (minimum 3 characters).");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      // Secret held strictly in component memory — never logged or stored in localStorage
      const res = await issueConfirmation(token, address.trim());
      setIssued(res);
      setConfStatus(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not issue confirmation.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleFirstConfirm() {
    if (!token || !issued) return;
    setError(null);
    setSubmitting(true);
    try {
      const st = await confirmOrderFirst(
        token,
        issued.confirmation_id,
        issued.confirmation_secret
      );
      setConfStatus(st);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "First confirmation failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSecondConfirm() {
    if (!token || !issued) return;
    setError(null);
    setSubmitting(true);
    try {
      const st = await confirmOrderSecond(
        token,
        issued.confirmation_id,
        issued.confirmation_secret
      );
      setConfStatus(st);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Second confirmation failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePlaceOrder() {
    if (!token || !issued) return;
    setError(null);
    setSubmitting(true);
    try {
      const order = await placeOrder(
        token,
        issued.confirmation_id,
        issued.confirmation_secret
      );
      await refreshCart();
      router.push(`/orders/${order.id}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Order placement failed.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!token) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-ink">Checkout</h1>
        <p className="mt-2 text-sm text-ink-muted">Please sign in first.</p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Go to Profile →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (loading) return <LoadingSkeleton className="mx-auto h-80 max-w-2xl" />;

  if (!preview || preview.items.length === 0) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-ink">Nothing to preview</h1>
        <p className="mt-2 text-sm text-ink-muted">Add dishes to your cart first.</p>
        <Link href="/restaurants" className="mt-6 inline-block">
          <GradientButton>Explore Restaurants</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  const requiresDouble = preview.total_inr > 2000;
  const currentStatus = confStatus?.status ?? issued?.status ?? null;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div>
        <Link href="/cart" className="text-xs font-semibold text-indigo-700 hover:underline">
          ← Back to Cart
        </Link>
        <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-ink">
          Order Preview &amp; Confirmation
        </h1>
        <p className="mt-1 text-sm text-ink-muted">
          Review exact server-calculated totals before explicitly confirming.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      <GlassCard strong className="space-y-4 p-6">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-ink">
              {preview.restaurant?.name ?? "Restaurant"}
            </h2>
            {preview.eta && (
              <p className="text-xs text-ink-muted">
                ETA: ~{preview.eta.total_eta_minutes} min{" "}
                {preview.eta.eta_is_estimated
                  ? "(estimated via city centre)"
                  : "(from coordinates)"}
              </p>
            )}
          </div>
          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              preview.is_orderable
                ? "bg-emerald-50 text-emerald-700"
                : "bg-rose-50 text-rose-700"
            }`}
          >
            {preview.is_orderable ? "Ready to confirm" : "Blocked by safety rules"}
          </span>
        </div>

        <ul className="divide-y divide-slate-200/60 border-y border-slate-200/60 text-sm">
          {preview.items.map((it) => (
            <li key={it.dish_id} className="flex justify-between py-2.5">
              <span className="text-ink">
                {it.quantity}× {it.name}
              </span>
              <span className="font-semibold text-ink">₹{it.line_total_inr}</span>
            </li>
          ))}
        </ul>

        <div className="flex items-center justify-between text-lg font-extrabold text-ink">
          <span>Final Total</span>
          <span className="accent-text">₹{preview.total_inr}</span>
        </div>

        {preview.rejection_reasons.length > 0 && (
          <div className="rounded-2xl bg-rose-50 p-3.5 text-xs text-rose-800 ring-1 ring-rose-200">
            <p className="font-bold">Cannot place order:</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {preview.rejection_reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        {preview.warnings.length > 0 && (
          <div className="rounded-2xl bg-amber-50 p-3.5 text-xs text-amber-900 ring-1 ring-amber-200">
            {preview.warnings.map((w) => (
              <p key={w}>{w}</p>
            ))}
          </div>
        )}
      </GlassCard>

      {preview.is_orderable && (
        <GlassCard strong className="space-y-4 p-6">
          <div>
            <label
              htmlFor="delivery-address"
              className="block text-xs font-bold uppercase tracking-wide text-ink-muted"
            >
              Delivery Address
            </label>
            <input
              id="delivery-address"
              type="text"
              value={address}
              disabled={!!issued}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="e.g., 12 MG Road, Bengaluru"
              className="mt-1.5 w-full rounded-2xl bg-white/90 px-4 py-3 text-sm text-ink ring-1 ring-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-400 disabled:opacity-60"
            />
          </div>

          <div className="rounded-2xl bg-indigo-50/80 px-4 py-3 text-xs text-indigo-900">
            {requiresDouble ? (
              <p>
                <strong>High-value protection:</strong> Your total of{" "}
                <strong>₹{preview.total_inr}</strong> is strictly above ₹2,000, so{" "}
                <strong>two separate explicit confirmations</strong> are required.
              </p>
            ) : (
              <p>
                Your total of <strong>₹{preview.total_inr}</strong> requires{" "}
                <strong>one explicit confirmation</strong> before placing.
              </p>
            )}
          </div>

          {!issued && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleIssue()}
              className="w-full py-3.5"
            >
              {submitting ? "Preparing…" : "Prepare Secure Confirmation"}
            </GradientButton>
          )}

          {issued && currentStatus === "issued" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleFirstConfirm()}
              className="w-full py-3.5"
            >
              {submitting
                ? "Confirming…"
                : requiresDouble
                  ? `Step 1 of 2: Confirm ₹${issued.total_inr}`
                  : `Explicitly Confirm Order (₹${issued.total_inr})`}
            </GradientButton>
          )}

          {issued && currentStatus === "first_confirmed" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleSecondConfirm()}
              className="w-full py-3.5"
            >
              {submitting
                ? "Confirming…"
                : `Step 2 of 2: Final Confirmation (₹${issued.total_inr})`}
            </GradientButton>
          )}

          {issued && currentStatus === "ready_to_place" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handlePlaceOrder()}
              className="w-full py-3.5"
            >
              {submitting ? "Placing Order…" : `Place Order · ₹${issued.total_inr}`}
            </GradientButton>
          )}
        </GlassCard>
      )}
    </div>
  );
}
