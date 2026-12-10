import { test, expect } from "@playwright/test";

test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");
test.use({ viewport: { width: 375, height: 812 } });

test("tour shows once, then not after reload", async ({ page }) => {
  await page.goto("/?tour=1");
  const dlg = page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ });
  await expect(dlg).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dlg).toBeHidden();
  await page.reload();
  await page.waitForTimeout(1200);
  await expect(dlg).toBeHidden();
});

test("tour stays off under automation by default", async ({ page }) => {
  await page.goto("/");
  await page.waitForTimeout(1200);
  await expect(page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ })).toBeHidden();
});

test("menu item 'Tur halaman' opens the tour", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Lainnya|More/ }).click();
  await page.getByRole("button", { name: /Tur halaman|Page tour/ }).click();
  await expect(page.getByRole("dialog", { name: /Tur terpandu|Guided tour/ })).toBeVisible();
});

for (const path of ["/", "/illusion", "/trust", "/replay", "/check", "/evidence"]) {
  test(`no horizontal scroll at ${path}`, async ({ page, request }) => {
    const r = await request.get(path);
    test.skip(r.status() === 404, `${path} does not exist yet`);
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    const [sw, cw] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
    expect(sw).toBeLessThanOrEqual(cw);
  });
}

test("bottom nav has 4 tabs of at least 44 px", async ({ page }) => {
  await page.goto("/");
  const items = page.locator(".gf-bottom").locator("a, button");
  await expect(items).toHaveCount(4);
  for (const el of await items.all()) expect((await el.boundingBox())!.height).toBeGreaterThanOrEqual(44);
});

test("manifest lists 192 and 512 icons", async ({ request }) => {
  const m = await (await request.get("/manifest.webmanifest")).json();
  const sizes = m.icons.map((i: { sizes: string }) => i.sizes);
  expect(sizes).toEqual(expect.arrayContaining(["192x192", "512x512"]));
});
