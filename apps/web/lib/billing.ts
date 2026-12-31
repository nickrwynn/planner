import { Capacitor, registerPlugin } from "@capacitor/core";
import { apiGet, apiPost } from "./api";

export type CatalogProduct = {
  product_id: string;
  plan: string;
  interval: string;
  price_cents: number;
  currency: string;
  display_price: string;
};

export type Catalog = {
  currency: string;
  trial_days: number;
  trial_plan: string;
  products: CatalogProduct[];
  plans: { id: string; name: string; monthly_cents: number; yearly_cents: number }[];
};

export type Entitlement = {
  plan: string;
  source: string;
  status: string;
  interval: string;
  trial_ends_at: string | null;
  current_period_end: string | null;
  expires_at: string | null;
  features: Record<string, boolean>;
  ai_requests_per_day: number;
  ai_requests_used_today: number;
  ai_requests_remaining_today: number;
  export_available: boolean;
};

type StoreKitPlugin = {
  purchase(options: { productId: string }): Promise<{ signedTransaction: string; productId: string }>;
  restore(): Promise<{ signedTransactions: string[] }>;
  finish(options?: { productId?: string }): Promise<void>;
};

const StoreKit = registerPlugin<StoreKitPlugin>("StoreKit");

export function loadCatalog(): Promise<Catalog> {
  return apiGet<Catalog>("/billing/catalog");
}

export function loadEntitlements(): Promise<Entitlement> {
  return apiGet<Entitlement>("/billing/entitlements");
}

export async function purchaseProduct(productId: string): Promise<Entitlement> {
  if (Capacitor.isNativePlatform()) {
    const result = await StoreKit.purchase({ productId });
    const entitlement = await apiPost<Entitlement>("/billing/storekit/transactions", {
      signed_transaction: result.signedTransaction,
      product_id: productId,
    });
    await StoreKit.finish({ productId });
    return entitlement;
  }
  return apiPost<Entitlement>("/billing/test/purchase", { product_id: productId });
}

export async function restorePurchases(): Promise<Entitlement> {
  if (!Capacitor.isNativePlatform()) {
    return loadEntitlements();
  }
  const result = await StoreKit.restore();
  if (!result.signedTransactions.length) {
    return loadEntitlements();
  }
  const entitlement = await apiPost<Entitlement>("/billing/storekit/restore", {
    signed_transactions: result.signedTransactions,
  });
  await StoreKit.finish({});
  return entitlement;
}

export function exportAccount(): Promise<unknown> {
  return apiGet("/billing/export");
}
