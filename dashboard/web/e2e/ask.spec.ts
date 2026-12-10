import { test, expect } from "@playwright/test";

test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");

test("ask panel answers with a Template label", async ({ page }) => {
  await page.goto("/trust");
  await page.getByRole("button", { name: /^(Tanya|Ask)/ }).first().click();
  const panel = page.getByTestId("ask-panel");
  await expect(panel).toBeVisible();
  await panel.getByRole("button", { name: /Jelaskan halaman ini|Explain this page/ }).click();
  await expect(panel.getByTestId("ask-source")).toHaveText("Template");
  await expect(panel.getByTestId("ask-facts")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
});

test("Ctrl K search finds a class and finding F8, Enter opens /trust#F8", async ({ page }) => {
  await page.goto("/readiness");
  await page.waitForLoadState("networkidle");
  await page.keyboard.press("Control+k");
  const box = page.getByRole("dialog", { name: /Cari|Search/ });
  await expect(box).toBeVisible();
  await box.getByRole("combobox").fill("SYN");
  await expect(box.getByRole("option", { name: /SYN Flood/ }).first()).toBeVisible();
  await expect(box.getByRole("option", { name: /F8/ })).toBeVisible();
  await box.getByRole("combobox").fill("F8");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/trust#F8$/);
});
