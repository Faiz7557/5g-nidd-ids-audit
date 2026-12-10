import { test, expect } from "@playwright/test";

test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");
test.use({ viewport: { width: 375, height: 812 } });

test("tour stays off by default even on first visit", async ({ page }) => {
  await page.goto("/readiness");
  await page.waitForTimeout(800);
  await expect(page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ })).toBeHidden();
});

test("?tour=start launches the cross-page tour, ArrowRight advances, S skips", async ({ page }) => {
  await page.goto("/readiness?tour=start");
  const dlg = page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ });
  await expect(dlg).toBeVisible();
  await expect(dlg).toContainText("1 / 10");
  await page.keyboard.press("ArrowRight");
  await expect(dlg).toContainText("2 / 10");
  await page.keyboard.press("s");
  await expect(dlg).toBeHidden();
  await page.reload();
  await page.waitForTimeout(800);
  await expect(dlg).toBeHidden();
});

test("menu item 'Tur fitur' opens the tour and Escape skips it", async ({ page }) => {
  await page.goto("/readiness");
  await page.getByRole("button", { name: /Lainnya|More/ }).click();
  await page.getByTestId("tour-menu").click();
  const dlg = page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ });
  await expect(dlg).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dlg).toBeHidden();
});

for (const path of ["/", "/readiness", "/trust", "/replay", "/check", "/evidence"]) {
  test(`no horizontal scroll at ${path}`, async ({ page, request }) => {
    const r = await request.get(path);
    test.skip(r.status() === 404, `${path} does not exist yet`);
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const [sw, cw] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
    expect(sw).toBeLessThanOrEqual(cw);
  });
}

test("bottom nav on workspace has 4 tabs of at least 44 px", async ({ page }) => {
  await page.goto("/readiness");
  const items = page.locator(".gf-bottom").locator("a, button");
  await expect(items).toHaveCount(4);
  for (const el of await items.all()) expect((await el.boundingBox())!.height).toBeGreaterThanOrEqual(44);
});

test("manifest lists 192 and 512 icons", async ({ request }) => {
  const m = await (await request.get("/manifest.webmanifest")).json();
  const sizes = m.icons.map((i: { sizes: string }) => i.sizes);
  expect(sizes).toEqual(expect.arrayContaining(["192x192", "512x512"]));
});
