"use client";

import { useEffect } from "react";
import { applyA11yPreferences } from "../lib/a11y";
import { applyTheme, getStoredTheme } from "../lib/theme";

export function ThemeBoot() {
  useEffect(() => {
    applyTheme(getStoredTheme());
    applyA11yPreferences();
  }, []);
  return null;
}
