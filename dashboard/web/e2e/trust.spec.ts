import { test, expect } from "@playwright/test";
import { REPO_URL } from "../lib/brand";

test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");

test("trust page: 8 finding cards, anchors, log links", async ({ page }) => {
  await page.goto("/trust");
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  for (let i = 1; i <= 8; i++) await expect(page.locator(`#F${i}`).getByTestId(`finding-F${i}`)).toBeVisible();
  const href = await page.getByTestId("finding-F1").getByRole("link").getAttribute("href");
  expect(href).toMatch(new RegExp(`^${REPO_URL}/blob/main/\\S+$`));
  expect(await page.getByTestId("finding-F3").getByRole("link").getAttribute("href")).not.toContain(" ");
});

test("trust#F8 scrolls to the card", async ({ page }) => {
  await page.goto("/trust#F8");
  await expect(page.getByTestId("finding-F8")).toBeInViewport();
});

test("trust: protocol, pitfalls, limits", async ({ page }) => {
  await page.goto("/trust");
  const steps = page.locator("#protocol").getByTestId("protocol-step");
  await expect(steps).toHaveCount(6);
  await expect(steps.nth(4)).toContainText("G4");
  await expect(page.getByTestId("pitfall")).toHaveCount(6);
  await expect(page.locator("#limits li")).toHaveCount(5);
});
