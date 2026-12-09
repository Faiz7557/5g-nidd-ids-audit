import { expect, test } from "@playwright/test";

test("waking banner shows while /health fails, then clears", async ({ page }) => {
  let calls = 0;
  await page.route("**/health", (route) => (++calls <= 2 ? route.abort() : route.fulfill({ json: { status: "ok" } })));
  await page.goto("/");
  await expect(page.getByText("Server sedang dibangunkan")).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  await expect(page.getByText("Server sedang dibangunkan")).toBeHidden({ timeout: 20_000 });
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
});
