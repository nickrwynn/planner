export type FontScale = "default" | "large" | "xlarge";

const FONT_KEY = "aos_font_scale";
const MOTION_KEY = "aos_reduced_motion";

export function getStoredFontScale(): FontScale {
  if (typeof window === "undefined") return "default";
  const value = localStorage.getItem(FONT_KEY);
  if (value === "large" || value === "xlarge") return value;
  return "default";
}

export function getStoredReducedMotion(): boolean {
  if (typeof window === "undefined") return false;
  return localStorage.getItem(MOTION_KEY) === "1";
}

export function applyA11yPreferences(fontScale = getStoredFontScale(), reducedMotion = getStoredReducedMotion()): void {
  if (typeof document === "undefined") return;
  document.documentElement.setAttribute("data-font-scale", fontScale);
  document.documentElement.setAttribute("data-reduced-motion", reducedMotion ? "1" : "0");
}

export function setFontScale(scale: FontScale): void {
  localStorage.setItem(FONT_KEY, scale);
  applyA11yPreferences(scale, getStoredReducedMotion());
}

export function setReducedMotion(enabled: boolean): void {
  localStorage.setItem(MOTION_KEY, enabled ? "1" : "0");
  applyA11yPreferences(getStoredFontScale(), enabled);
}
