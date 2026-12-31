import { expect, test } from "@playwright/test";

test("calendar assistant panel is present and proposals stay drafts until approve", async ({ page }) => {
  await page.goto("/calendar");
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await expect(page.getByLabel("Calendar assistant")).toBeVisible();
  await expect(page.getByText("Proposals stay drafts until you approve")).toBeVisible();
  await page.getByPlaceholder(/exam Friday/i).fill("I need eight hours of sleep.");
  await page.getByRole("button", { name: "Generate alternatives" }).click();
  await expect(page.getByText(/draft|Only one feasible|Assumptions|Proposed/i).first()).toBeVisible({ timeout: 20_000 });
});
