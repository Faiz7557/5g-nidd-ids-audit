import { expect, test } from "@playwright/test";

test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");

const m1 = ["/", "/?mode=cards", "/readiness", "/trust"];
const routes = [
  ...m1,
  "/replay",
  "/evidence",
  `/evidence/${encodeURIComponent("B|F2|P3b|0|xgb|9c")}`,
  "/models/xgb-F3-bs2",
  "/check",
];

for (const r of routes) {
  test(`one h1 and lang attr: ${r}`, async ({ page }) => {
    await page.goto(r);
    await expect(page.locator("h1")).toHaveCount(1);
    await expect(page.locator("html")).toHaveAttribute("lang", /^(id|en)$/);
  });
}

test("one h1 and lang attr: /check/<id>", async ({ page }) => {
  await page.goto("/check");
  await page.getByRole("button", { name: /Coba sampel BS1|Try sample BS1/ }).click();
  await expect(page).toHaveURL(/\/check\/[0-9a-f-]{36}$/);
  await expect(page.locator("h1")).toHaveCount(1);
  await expect(page.locator("html")).toHaveAttribute("lang", /^(id|en)$/);
});

test("no horizontal scroll at 375 px", async ({ page }, info) => {
  test.skip(info.project.name !== "mobile", "375 px check runs in the mobile project");
  for (const r of routes) {
    await page.goto(r);
    await page.locator("h1").waitFor();
    const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(over, r).toBeLessThanOrEqual(0);
  }
});

test("main controls are at least 44 px tall on mobile", async ({ page }, info) => {
  test.skip(info.project.name !== "mobile", "touch targets matter on mobile");
  await page.goto("/readiness");
  await page.locator("[data-hydrated]").waitFor();
  // Tailwind h-11 is rem based and the root is 14 px, so the controls use 44px literals.
  for (const c of await page.locator('[role="radio"], button:visible, a.pill').all()) {
    const b = await c.boundingBox();
    if (b) expect(b.height, (await c.textContent()) ?? "").toBeGreaterThanOrEqual(43.5);
  }
});

test("keyboard focus is visible on buttons and radios", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "Tab focus needs a keyboard");
  await page.goto("/readiness");
  await page.locator("[data-hydrated]").waitFor();
  const seen = new Set<string>();
  for (let i = 0; i < 25; i++) {
    await page.keyboard.press("Tab");
    const r = await page.evaluate(() => {
      const e = document.activeElement as HTMLElement;
      if (!e || e === document.body) return null;
      const role = e.getAttribute("role") ?? e.tagName.toLowerCase();
      const cs = getComputedStyle(e);
      return { role, ok: cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0 || cs.boxShadow !== "none" };
    });
    if (r && (r.role === "radio" || r.role === "button")) {
      expect(r.ok, `focus ring on ${r.role}`).toBe(true);
      seen.add(r.role);
    }
  }
  expect(seen.size).toBeGreaterThan(0);
});
