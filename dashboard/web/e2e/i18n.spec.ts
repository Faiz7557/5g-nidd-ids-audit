import { expect, test } from "@playwright/test";

test("switching to EN keeps the config and changes number format", async ({ page }) => {
  await page.goto("/readiness?feat=F2");
  await expect(page.getByTestId("kpis")).toContainText("0,9023");
  if ((page.viewportSize()?.width ?? 1440) < 1024) {
    await page.getByTestId("sidebar-toggle").click();
  }
  await page.getByRole("button", { name: "EN", exact: true }).click();
  await expect(page).toHaveURL(/feat=F2/);
  await expect(page.getByTestId("verdict")).toContainText("Not ready");
  await expect(page.getByTestId("kpis")).toContainText(/0\.9\d{3}/);
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
});
