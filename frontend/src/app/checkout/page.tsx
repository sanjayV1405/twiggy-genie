"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ErrorBanner,
  GlassCard,
  GradientButton,
  LoadingSkeleton,
} from "@/components/ui/Primitives";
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
        setError(err instanceof Error ? err.message : "Could not load your order summary.")
      )
      .finally(() => setLoading(false));
  }, [token]);

  async function handleIssue() {
    if (!token) return;
    if (address.trim().length < 3) {
      setError("Please enter your delivery address.");
      return;
    }
    setError(null);
    setSubmitting(true);
    try {
      // Confirmation secret stays strictly in memory — never logged or stored
      const res = await issueConfirmation(token, address.trim());
      setIssued(res);
      setConfStatus(null);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not prepare order confirmation.");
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
      setError(err instanceof Error ? err.message : "Could not place your order.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!token) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-graphite">Checkout</h1>
        <p className="mt-2 text-sm text-graphite-muted">Please sign in to continue.</p>
        <Link href="/profile" className="mt-6 inline-block">
          <GradientButton>Sign in →</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  if (loading) return <LoadingSkeleton className="mx-auto h-80 max-w-2xl" />;

  if (!preview || preview.items.length === 0) {
    return (
      <GlassCard strong className="mx-auto max-w-lg p-10 text-center">
        <h1 className="text-2xl font-extrabold text-graphite">Your cart is empty</h1>
        <p className="mt-2 text-sm text-graphite-muted">Add a few dishes first.</p>
        <Link href="/restaurants" className="mt-6 inline-block">
          <GradientButton>Explore restaurants</GradientButton>
        </Link>
      </GlassCard>
    );
  }

  const requiresDouble = preview.total_inr > 2000;
  const currentStatus = confStatus?.status ?? issued?.status ?? null;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="animate-rise-in">
        <Link
          href="/cart"
          className="liquid-pill inline-flex items-center rounded-full px-3.5 py-1 text-xs font-semibold text-graphite-muted hover:text-graphite"
        >
          ← Back to Cart
        </Link>
        <h1 className="mt-3 text-3xl font-extrabold tracking-[-0.03em] text-graphite">
          Checkout
        </h1>
        <p className="mt-1 text-sm text-graphite-muted">
          Review your order and confirm when you&apos;re ready.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      <GlassCard strong className="animate-rise-delay-1 space-y-4 p-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-lg font-extrabold text-graphite">
              {preview.restaurant?.name ?? "Restaurant"}
            </h2>
            {preview.eta && (
              <p className="mt-0.5 text-xs font-medium text-graphite-muted">
                Estimated delivery: ~{preview.eta.total_eta_minutes} min
                {preview.eta.eta_is_estimated ? " (est.)" : ""}
              </p>
            )}
          </div>
          <span
            className={`rounded-full px-3 py-1 text-xs font-bold ${
              preview.is_orderable
                ? "border border-success/25 bg-emerald-50 text-success"
                : "border border-brand/25 bg-blush text-brand-deep"
            }`}
          >
            {preview.is_orderable ? "Available" : "Unavailable"}
          </span>
        </div>

        <ul className="divide-y divide-line border-y border-line text-sm">
          {preview.items.map((it) => (
            <li key={it.dish_id} className="flex justify-between py-3">
              <span className="font-medium text-graphite">
                <span className="tabular-nums mr-1.5 font-bold text-graphite-muted">
                  {it.quantity}×
                </span>
                {it.name}
              </span>
              <span className="tabular-nums font-bold text-graphite">
                ₹{it.line_total_inr}
              </span>
            </li>
          ))}
        </ul>

        <div className="flex items-center justify-between text-xl font-extrabold text-graphite">
          <span>Total</span>
          <span className="tabular-nums text-brand">₹{preview.total_inr}</span>
        </div>

        {preview.rejection_reasons.length > 0 && (
          <div className="rounded-2xl border border-brand/25 bg-blush p-4 text-xs text-brand-deep">
            <p className="font-bold">Please check before ordering:</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {preview.rejection_reasons.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        )}

        {preview.warnings.length > 0 && (
          <div className="rounded-2xl border border-line bg-pearl p-3.5 text-xs text-graphite-muted">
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
              className="block text-xs font-bold uppercase tracking-wider text-graphite-muted"
            >
              Delivery address
            </label>
            <input
              id="delivery-address"
              name="delivery_address"
              type="text"
              autoComplete="street-address"
              value={address}
              disabled={Boolean(issued)}
              onChange={(e) => setAddress(e.target.value)}
              placeholder="e.g., 12 MG Road, Bengaluru"
              className="mt-2 w-full rounded-xl border border-line bg-pearl px-4 py-3 text-sm font-medium text-graphite focus:outline-none focus:ring-2 focus:ring-brand/35 disabled:opacity-60"
            />
          </div>

          <p className="rounded-xl bg-blush/70 px-4 py-3 text-xs leading-relaxed text-graphite">
            {requiresDouble ? (
              <>
                Your total of <strong className="tabular-nums">₹{preview.total_inr}</strong> is
                over ₹2,000, so we&apos;ll ask for <strong>two confirmations</strong> before
                placing the order.
              </>
            ) : (
              <>
                Please confirm your total of{" "}
                <strong className="tabular-nums">₹{preview.total_inr}</strong> to place this
                order.
              </>
            )}
          </p>

          {!issued && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleIssue()}
              variant="ink"
              className="w-full py-3.5"
            >
              {submitting ? "Preparing…" : "Continue to confirm"}
            </GradientButton>
          )}

          {issued && currentStatus === "issued" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleFirstConfirm()}
              variant="mint"
              className="w-full py-3.5"
            >
              {submitting
                ? "Confirming…"
                : requiresDouble
                  ? `Confirm step 1 of 2 · ₹${issued.total_inr}`
                  : `Confirm order · ₹${issued.total_inr}`}
            </GradientButton>
          )}

          {issued && currentStatus === "first_confirmed" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handleSecondConfirm()}
              variant="mint"
              className="w-full py-3.5"
            >
              {submitting
                ? "Confirming…"
                : `Confirm step 2 of 2 · ₹${issued.total_inr}`}
            </GradientButton>
          )}

          {issued && currentStatus === "ready_to_place" && (
            <GradientButton
              disabled={submitting}
              onClick={() => void handlePlaceOrder()}
              className="w-full py-3.5"
            >
              {submitting ? "Placing order…" : `Place order · ₹${issued.total_inr}`}
            </GradientButton>
          )}
        </GlassCard>
      )}
    </div>
  );
}
