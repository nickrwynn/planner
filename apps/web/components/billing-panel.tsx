"use client";

import { useCallback, useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "./async-state";
import { toErrorMessage } from "../lib/api";
import {
  exportAccount,
  loadCatalog,
  loadEntitlements,
  purchaseProduct,
  restorePurchases,
  type Catalog,
  type Entitlement,
} from "../lib/billing";

export function BillingPanel() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [entitlement, setEntitlement] = useState<Entitlement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyProduct, setBusyProduct] = useState<string | null>(null);
  const [exportNote, setExportNote] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setError(null);
    setLoading(true);
    try {
      const [nextCatalog, nextEntitlement] = await Promise.all([loadCatalog(), loadEntitlements()]);
      setCatalog(nextCatalog);
      setEntitlement(nextEntitlement);
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function buy(productId: string) {
    setBusyProduct(productId);
    setError(null);
    try {
      const next = await purchaseProduct(productId);
      setEntitlement(next);
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setBusyProduct(null);
    }
  }

  async function restore() {
    setBusyProduct("restore");
    setError(null);
    try {
      setEntitlement(await restorePurchases());
    } catch (e) {
      setError(toErrorMessage(e));
    } finally {
      setBusyProduct(null);
    }
  }

  async function downloadExport() {
    setExportNote(null);
    try {
      const payload = await exportAccount();
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "studyflows-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setExportNote("Export downloaded. Your data stays available on the free plan.");
    } catch (e) {
      setError(toErrorMessage(e));
    }
  }

  return (
    <section className="card" aria-labelledby="billing-heading" style={{ display: "grid", gap: 12 }}>
      <div>
        <h2 id="billing-heading" style={{ margin: 0, fontSize: 18 }}>
          Plan and billing
        </h2>
        <p className="pageIntro" style={{ marginBottom: 0 }}>
          Calendar is $4.99/month or $39.99/year. Complete is $8.99/month or $79.99/year. New accounts
          get a 14-day Complete trial, then a permanent free tier. Purchases use App Store test mode
          until live StoreKit keys are configured.
        </p>
      </div>

      {loading ? <LoadingState label="Loading plan..." /> : null}
      {!loading && error ? <ErrorState title="Billing unavailable" message={error} onRetry={refresh} /> : null}

      {!loading && !error && entitlement ? (
        <div data-testid="content-state" style={{ display: "grid", gap: 8 }}>
          <div>
            Current plan: <strong>{entitlement.plan}</strong> ({entitlement.status})
          </div>
          {entitlement.trial_ends_at && entitlement.status === "trialing" ? (
            <div style={{ color: "var(--fg-muted)", fontSize: 13 }}>
              Complete trial ends {new Date(entitlement.trial_ends_at).toLocaleString()}
            </div>
          ) : null}
          <div style={{ color: "var(--fg-muted)", fontSize: 13 }}>
            AI requests today: {entitlement.ai_requests_used_today} / {entitlement.ai_requests_per_day}
            {" · "}
            {entitlement.ai_requests_remaining_today} remaining
          </div>
        </div>
      ) : null}

      {!loading && !error && catalog ? (
        <div style={{ display: "grid", gap: 8 }}>
          {catalog.products.map((product) => (
            <div
              key={product.product_id}
              style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "center" }}
            >
              <div>
                <div style={{ fontWeight: 600 }}>
                  {product.plan === "calendar" ? "StudyFlows Calendar" : "StudyFlows Complete"} ·{" "}
                  {product.interval === "month" ? "Monthly" : "Yearly"}
                </div>
                <div style={{ color: "var(--fg-muted)", fontSize: 13 }}>{product.display_price}</div>
              </div>
              <button
                type="button"
                disabled={busyProduct !== null}
                onClick={() => void buy(product.product_id)}
              >
                {busyProduct === product.product_id ? "Working…" : "Choose"}
              </button>
            </div>
          ))}
        </div>
      ) : null}

      {!loading && !catalog && !error ? <EmptyState message="No billing catalog is available." /> : null}

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button type="button" onClick={() => void restore()} disabled={busyProduct !== null}>
          Restore purchases
        </button>
        <button type="button" onClick={() => void downloadExport()}>
          Export my data
        </button>
      </div>
      {exportNote ? <div style={{ fontSize: 13, color: "var(--fg-muted)" }}>{exportNote}</div> : null}
    </section>
  );
}
