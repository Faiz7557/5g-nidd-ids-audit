import { test, expect } from "@playwright/test";

// /_dev pages return 404 in production builds by design.
const gallery = process.env.E2E_PROD ? test.skip : test;

gallery("status chips have icon and word", async ({ page }) => {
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

gallery("charts render a canvas and a screen-reader table", async ({ page }) => {
  await page.goto("/_dev/components");
  const charts = page.getByTestId("echart");
  await expect(charts.first().locator("canvas")).toBeVisible();
  expect(await charts.count()).toBeGreaterThanOrEqual(4);
  await expect(page.locator("table.sr-only").first()).toBeAttached();
});

gallery("segmented control moves with arrow keys and skips disabled", async ({ page }) => {
  await page.goto("/_dev/components");
  const b = page.getByRole("radio", { name: "B" });
  await b.focus();
  await page.keyboard.press("ArrowRight"); // C is disabled, wraps to A
  await expect(page.getByRole("radio", { name: "A" })).toBeChecked();
});

test.describe("evidence and model cards", () => {
  test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");
  const api = `http://localhost:${process.env.E2E_PROD ? 8100 : 8000}`;
  const rows = (page: import("@playwright/test").Page, id = "cfg-row") => page.locator(`[data-testid=${id}]:visible`);
  const KEY = encodeURIComponent("B|F2|P3b|0|rf|9c");

  test("filter reduces rows, row click opens the run, no table at 375 px", async ({ page }) => {
    await page.goto("/evidence");
    const all = await rows(page).count();
    await page.goto("/evidence?scen=P3b&data=B");
    const some = await rows(page).count();
    expect(some).toBeGreaterThan(0);
    expect(some).toBeLessThan(all);
    const mobile = (page.viewportSize()?.width ?? 1000) < 500;
    if (mobile) await rows(page).first().getByRole("link").click();
    else await rows(page).first().click({ position: { x: 5, y: 5 } }); // the row itself, not the link
    await expect(page).toHaveURL(/\/evidence\/B%7C|\/evidence\/B\|/);
    if (mobile) {
      await page.goto("/evidence");
      await expect(page.locator("table:visible")).toHaveCount(0);
    }
  });

  test("source chip switches to the model zoo and the lowest-detection column names a class", async ({ page }) => {
    await page.goto("/evidence");
    await expect(page.locator("[data-testid=min-det]:visible").first()).toContainText(/[A-Za-z]/);
    await page.goto("/evidence?source=zoo&model=resnet");
    expect(await rows(page).count()).toBeGreaterThan(0);
    await expect(rows(page).first()).toContainText("resnet");
  });

  test("run with a confusion matrix shows a 9 x 9 grid and highlights ?row", async ({ page }) => {
    await page.goto(`/evidence/${encodeURIComponent("B|F2|P3b|0|xgb|9c")}?row=SYNFlood`);
    const grid = page.getByTestId("confusion-grid");
    await expect(grid.locator("tbody tr")).toHaveCount(9);
    await expect(grid.locator("tbody tr").first().locator("td")).toHaveCount(9);
    await expect(grid.getByRole("rowheader", { name: "SYNFlood" })).toHaveClass(/font-bold/);
  });

  test("run detail lists 3 values per seed", async ({ page }) => {
    await page.goto(`/evidence/${KEY}`);
    await expect(page.getByTestId("seed")).toHaveCount(3);
  });

  test("#verdicts has 16 rows and no Ready verdict", async ({ page }) => {
    await page.goto("/evidence#verdicts");
    await expect(rows(page, "verdict-row")).toHaveCount(16);
    await expect(page.locator("#verdicts [data-status=ready]")).toHaveCount(0);
  });

  test("model card names evasion under known weaknesses", async ({ page, request }) => {
    const list = await (await request.get(`${api}/models`)).json();
    expect(list.map((m: { id: string }) => m.id)).toContain("xgb-F3-bs2");
    await page.goto("/models/xgb-F3-bs2");
    const sec = page.locator("#weaknesses");
    await expect(sec.getByRole("heading")).toContainText(/Kelemahan yang diketahui|Known weaknesses/);
    await expect(sec).toContainText(/evasion/i);
  });
});
