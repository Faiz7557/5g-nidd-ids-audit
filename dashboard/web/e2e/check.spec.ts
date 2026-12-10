import { test, expect } from "@playwright/test";

test.describe("check your data", () => {
  test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");

  test("sample BS1 gives 8 check cards and a verdict", async ({ page }) => {
    await page.goto("/check");
    await page.getByRole("button", { name: /Coba sampel BS1|Try sample BS1/ }).click();
    await expect(page).toHaveURL(/\/check\/[0-9a-f-]{36}$/);
    await expect(page.getByTestId("verdict")).toBeVisible({ timeout: 60_000 });
    for (let i = 1; i <= 8; i++) await expect(page.getByTestId(`gate-U${i}`)).toBeVisible();

    const [dl] = await Promise.all([page.waitForEvent("download"), page.getByTestId("download-json").click()]);
    expect(dl.suggestedFilename()).toMatch(/\.json$/);
  });

  test("a .txt file is rejected on the client without navigating", async ({ page }) => {
    await page.goto("/check");
    await page.waitForLoadState("networkidle"); // let React hydrate before the change event
    await page.getByTestId("file").setInputFiles({ name: "a.txt", mimeType: "text/plain", buffer: Buffer.from("x") });
    await expect(page.getByTestId("check-error")).toContainText(/Hanya file CSV|CSV files only/);
    await expect(page).toHaveURL(/\/check$/);
  });
});
