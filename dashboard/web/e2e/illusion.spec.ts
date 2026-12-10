import { test, expect } from "@playwright/test";

// Needs the API (E2E_API=1). Default language is Indonesian (no cookie).
const cards = "/?mode=cards";

test("six cards, reference card has the tag and no evidence link, one h1", async ({ page }) => {
  await page.goto(cards);
  for (let i = 0; i < 6; i++) await expect(page.getByTestId(`ladder-${i}`)).toBeVisible();
  const c0 = page.getByTestId("ladder-0");
  await expect(c0.getByTestId("source-tag")).toHaveText("Rujukan");
  await expect(c0.locator('a[href^="/evidence/"]')).toHaveCount(0);
  await expect(page.locator("h1")).toHaveCount(1);
});

test("Lanjut opens the next card and closes the previous one", async ({ page }) => {
  await page.goto(cards);
  const head = (i: number) => page.getByTestId(`ladder-${i}`).getByRole("button", { expanded: true });
  await expect(head(0)).toHaveCount(1);
  await page.getByRole("button", { name: "Lanjut" }).click();
  await expect(page.getByTestId("ladder-0").locator('button[aria-expanded="true"]')).toHaveCount(0);
  await expect(page.getByTestId("ladder-1").locator('button[aria-expanded="true"]')).toHaveCount(1);
  await page.keyboard.press("ArrowLeft");
  await expect(page.getByTestId("ladder-0").locator('button[aria-expanded="true"]')).toHaveCount(1);
});

test("numbers: leak, TTL both sides, evidence links on cards 1-5, verdict zero Ready, dual CTAs", async ({ page }) => {
  await page.goto(cards);
  await expect(page.getByTestId("ladder-1")).toContainText("98,12%");
  await expect(page.getByTestId("ladder-5")).toContainText("alarm");
  for (let i = 1; i <= 5; i++) {
    const href = await page.getByTestId(`ladder-value-${i}`).getAttribute("href");
    expect(href, `card ${i}`).toMatch(/^\/evidence\//);
  }
  await expect(page.getByTestId("story-verdict").locator("div.flex-col", { hasText: "Siap" }).first().locator(".num")).toHaveText("0");
  await expect(page.getByTestId("story-recs").getByRole("link", { name: /Mulai tur fitur/ })).toHaveAttribute("href", "/readiness?tour=start");
  await expect(page.getByTestId("story-recs").getByRole("link", { name: /Langsung ke dashboard/ })).toHaveAttribute("href", "/readiness");
});

test("/illusion redirects to / and preserves mode", async ({ page }) => {
  await page.goto("/illusion?mode=cards");
  await expect(page).toHaveURL(/\/\?mode=cards$/);
  await expect(page.getByTestId("story-cards")).toBeVisible();
});

test("landing header has skip to dashboard and Esc shortcut", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("landing-skip")).toHaveAttribute("href", "/readiness");
  await expect(page.getByTestId("landing-tour")).toHaveAttribute("href", "/readiness?tour=start");
  await page.keyboard.press("Escape");
  await expect(page).toHaveURL(/\/readiness$/);
});

test("reduced motion starts in card mode", async ({ browser }) => {
  const ctx = await browser.newContext({ reducedMotion: "reduce" });
  const page = await ctx.newPage();
  await page.goto("/");
  await expect(page.getByTestId("story-cards")).toBeVisible();
  await expect(page.getByTestId("story-scroll")).toHaveCount(0);
  await ctx.close();
});

test("story mode: full width, no horizontal scroll, spaces kept, verdict notes unclipped, no kedhar request", async ({ page }) => {
  const hosts: string[] = [];
  page.on("request", (r) => hosts.push(new URL(r.url()).host));
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const root = page.getByTestId("story-scroll");
  await expect(root).toBeVisible();
  const [sw, cw] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
  expect(sw).toBeLessThanOrEqual(cw);
  await expect.poll(async () => (await root.boundingBox())!.width).toBeGreaterThan(1200);
  await expect(page.locator("h1")).toHaveCount(1);

  const line = page.locator(".ns-line");
  await expect(line).toHaveAttribute("aria-label", /alarm palsu/);
  expect(await line.evaluate((e) => e.textContent ?? "")).toMatch(/alarm\s+palsu.*ikut\s+naik/);
  expect(await line.evaluate((e) => e.textContent ?? "")).toMatch(/SYN\s+Flood/);
  expect(await line.evaluate((e) => e.textContent ?? "")).not.toContain("SYNFlood");

  // verdict note for Siap shows its count and stays fully inside viewport after scrolling to the last track
  await page.evaluate(() => {
    const c = document.querySelector(".ns-trackC") as HTMLElement;
    window.scrollTo(0, c.getBoundingClientRect().top + scrollY + 700);
  });
  const siap = page.locator('.ns-note[data-note="ready"]');
  await expect(siap).toHaveCSS("opacity", "1");
  await expect(siap.locator(".ns-nnum")).toHaveText("0");
  const box = await siap.boundingBox();
  expect(box!.y + box!.height).toBeLessThanOrEqual(800);

  expect(hosts.filter((h) => h.includes("kedhar-components.pages.dev"))).toEqual([]);
});

test("anchors exist for every step in story mode", async ({ page }) => {
  await page.goto("/");
  for (const id of ["reported", "leak", "labels", "clean", "site", "ttl", "verdicts"]) await expect(page.locator(`#${id}`)).toBeAttached();
});
