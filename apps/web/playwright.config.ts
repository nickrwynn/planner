import { defineConfig } from "@playwright/test";

const bearerSpec = /auth-bearer\.spec\.ts/;

export default defineConfig({
  testDir: "./e2e",
  timeout: 90_000,
  forbidOnly: !!process.env.CI,
  use: {
    baseURL: process.env.E2E_WEB_BASE_URL ?? "http://localhost:3000"
  },
  projects: [
    {
      name: "dev",
      testIgnore: bearerSpec
    },
    {
      name: "bearer",
      testMatch: bearerSpec,
      fullyParallel: false,
      workers: 1,
      use: {
        trace: "off",
        screenshot: "off",
        video: "off"
      }
    }
  ]
});
