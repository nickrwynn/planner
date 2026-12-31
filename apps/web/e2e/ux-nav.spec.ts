import { expect, test } from "@playwright/test";

test("primary navigation matches the approved Today IA", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
  for (const label of ["Today", "Calendar", "Learning Paths", "Study", "Library", "Insights"]) {
    await expect(page.getByRole("link", { name: label, exact: true })).toBeVisible();
  }
  await expect(page.getByRole("link", { name: "Settings", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeVisible();
});

test("Today answers the five dashboard questions", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "What do I need to do?" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What should I learn?" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "What should I do next?" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "How am I progressing?" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Is my schedule realistic?" })).toBeVisible();
});

test("settings exposes accessibility controls without a disclosure prompt", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
  await expect(page.getByLabel("Text size")).toBeVisible();
  await expect(page.getByLabel("App style preset")).toBeVisible();
  await expect(page.getByText("does not ask you to disclose a disability")).toBeVisible();
});
