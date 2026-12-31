"use client";

import { AppearanceSettings } from "../../components/appearance-settings";
import { BillingPanel } from "../../components/billing-panel";

export default function SettingsPage() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Settings</h1>
        <p className="pageIntro">Account, plan, appearance, accessibility, and integrations.</p>
      </div>
      <BillingPanel />
      <AppearanceSettings />
    </div>
  );
}
