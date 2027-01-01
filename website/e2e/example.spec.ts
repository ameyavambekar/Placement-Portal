import { expect, test } from "@playwright/test";

// The simplest journey: copy this one to start a new file.
test("the front page opens", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Jobs for SPPU graduates" })).toBeVisible();
});
