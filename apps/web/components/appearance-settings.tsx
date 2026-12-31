"use client";

import { useEffect, useState } from "react";
import { CanvasConnectPanel } from "./canvas-connect-panel";
import { applyA11yPreferences, getStoredFontScale, getStoredReducedMotion, setFontScale, setReducedMotion, type FontScale } from "../lib/a11y";
import {
  getPreferredVoiceUri,
  getSpeechRate,
  isSpeechSupported,
  listVoices,
  setPreferredVoiceUri,
  setSpeechRate,
  speakText,
  stopSpeaking,
} from "../lib/speech";
import { applyTheme, getStoredTheme, THEME_PRESETS, type ThemeId } from "../lib/theme";

export function AppearanceSettings() {
  const [theme, setTheme] = useState<ThemeId>("default");
  const [fontScale, setFontScaleState] = useState<FontScale>("default");
  const [reducedMotion, setReducedMotionState] = useState(false);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voiceUri, setVoiceUri] = useState("");
  const [speechRate, setSpeechRateState] = useState(1);
  const [speechPreviewBusy, setSpeechPreviewBusy] = useState(false);

  useEffect(() => {
    setTheme(getStoredTheme());
    setFontScaleState(getStoredFontScale());
    setReducedMotionState(getStoredReducedMotion());
    setVoiceUri(getPreferredVoiceUri() || "");
    setSpeechRateState(getSpeechRate());
    applyA11yPreferences();
    void listVoices().then((v) => setVoices(v));
  }, []);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <CanvasConnectPanel />

      <section className="card" style={{ display: "grid", gap: 10 }} aria-labelledby="appearance-heading">
        <h2 id="appearance-heading" style={{ margin: 0, fontSize: 18 }}>
          Appearance and accessibility
        </h2>
        <p className="pageIntro" style={{ margin: 0 }}>
          These controls are available to everyone. StudyFlows does not ask you to disclose a disability.
        </p>
        <label style={{ display: "grid", gap: 6 }}>
          Style preset
          <select
            aria-label="App style preset"
            value={theme}
            onChange={(e) => {
              const next = e.target.value as ThemeId;
              setTheme(next);
              applyTheme(next);
            }}
          >
            {THEME_PRESETS.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
        <label style={{ display: "grid", gap: 6 }}>
          Text size
          <select
            aria-label="Text size"
            value={fontScale}
            onChange={(e) => {
              const next = e.target.value as FontScale;
              setFontScaleState(next);
              setFontScale(next);
            }}
          >
            <option value="default">Default</option>
            <option value="large">Large</option>
            <option value="xlarge">Extra large</option>
          </select>
        </label>
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <input
            type="checkbox"
            checked={reducedMotion}
            onChange={(e) => {
              setReducedMotionState(e.target.checked);
              setReducedMotion(e.target.checked);
            }}
          />
          Reduce motion
        </label>
      </section>

      <section className="card" style={{ display: "grid", gap: 10 }} aria-labelledby="speech-heading">
        <h2 id="speech-heading" style={{ margin: 0, fontSize: 18 }}>
          Read aloud voice
        </h2>
        {!isSpeechSupported() ? (
          <div style={{ fontSize: 13, color: "var(--muted)" }}>
            This browser doesn’t expose speech synthesis. On iPad Safari / the StudyFlows app, voices should appear here.
          </div>
        ) : (
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
            <select
              aria-label="Read aloud voice"
              value={voiceUri}
              onChange={(e) => {
                const next = e.target.value;
                setVoiceUri(next);
                setPreferredVoiceUri(next || null);
              }}
              style={{ padding: 8, minWidth: 260, maxWidth: "100%" }}
            >
              <option value="">System default (English preferred)</option>
              {voices.map((v) => (
                <option key={v.voiceURI} value={v.voiceURI}>
                  {v.name} ({v.lang}){v.default ? " · default" : ""}
                </option>
              ))}
            </select>
            <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 13 }}>
              Speed
              <input
                type="range"
                min={0.7}
                max={1.4}
                step={0.05}
                value={speechRate}
                onChange={(e) => {
                  const next = Number(e.target.value);
                  setSpeechRateState(next);
                  setSpeechRate(next);
                }}
              />
              <span>{speechRate.toFixed(2)}×</span>
            </label>
            <button
              type="button"
              disabled={speechPreviewBusy}
              onClick={() => {
                setSpeechPreviewBusy(true);
                void speakText("This is your StudyFlows read aloud voice.", {
                  voiceUri: voiceUri || null,
                  onEnd: () => setSpeechPreviewBusy(false),
                  onError: () => setSpeechPreviewBusy(false),
                });
              }}
            >
              {speechPreviewBusy ? "Playing…" : "Preview"}
            </button>
            <button type="button" onClick={() => stopSpeaking()}>
              Stop
            </button>
          </div>
        )}
      </section>
    </div>
  );
}
