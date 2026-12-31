"use client";

import { BillingPanel } from "../../components/billing-panel";

export default function SettingsPage() {
  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div>
        <h1 style={{ margin: 0 }}>Settings</h1>
        <p className="pageIntro">Account, plan, and data export. Appearance stays on the dashboard until the UX package moves it.</p>
      </div>
      <BillingPanel />
    </div>
  );
}
