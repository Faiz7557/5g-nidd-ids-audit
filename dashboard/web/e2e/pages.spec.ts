import { test, expect } from "@playwright/test";

// /_dev pages return 404 in production builds by design.
test.skip(!!process.env.E2E_PROD, "dev-only component gallery");

test("status chips have icon and word", async ({ page }) => {
  await page.goto("/_dev/components");
  const chips = page.getByTestId("status-chip");
  await expect(chips.first()).toBeVisible();
  // 10 statuses in the gallery row, plus other chips used by the other components.
  const kinds = new Set<string>();
  for (const c of await chips.all()) {
    await expect(c.locator("svg")).toHaveCount(1);
    expect(((await c.textContent()) ?? "").trim()).not.toBe("");
    kinds.add((await c.getAttribute("data-status")) ?? "");
  }
  expect(kinds.size).toBe(10);
});

test("charts render a canvas and a screen-reader table", async ({ page }) => {
  await page.goto("/_dev/components");
  const charts = page.getByTestId("echart");
  await expect(charts.first().locator("canvas")).toBeVisible();
  expect(await charts.count()).toBeGreaterThanOrEqual(4);
  await expect(page.locator("table.sr-only").first()).toBeAttached();
});

test("segmented control moves with arrow keys and skips disabled", async ({ page }) => {
  await page.goto("/_dev/components");
  const b = page.getByRole("radio", { name: "B" });
  await b.focus();
  await page.keyboard.press("ArrowRight"); // C is disabled, wraps to A
  await expect(page.getByRole("radio", { name: "A" })).toBeChecked();
});
