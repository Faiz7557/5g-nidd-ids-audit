import { expect, test, type Page } from "@playwright/test";

const openControlsIfMobile = async (page: Page) => {
  if ((page.viewportSize()?.width ?? 1440) < 1024) {
    await page.getByTestId("sidebar-toggle").click();
  }
};

test("default matches the paper figure", async ({ page }) => {
  await page.goto("/readiness");
  await expect(page.getByTestId("verdict")).toContainText("Tidak siap");
  const kpi = page.getByTestId("kpis");
  await expect(kpi).toContainText("9,2");
  await expect(kpi).toContainText("< 1");
  await expect(kpi).toContainText("0,9964 → 0,9023");
  await expect(kpi).toContainText("2 dari 5");
  await expect(page.getByTestId("gates")).toContainText("Heuristik");
  await expect(page.getByTestId("verdict")).toContainText("Skor turun 0,0941");
});

test("removing TTL changes the verdict and raises alarms", async ({ page }) => {
  await page.goto("/readiness");
  await openControlsIfMobile(page);
  await page.getByRole("radio", { name: /tanpa TTL/i }).click();
  await expect(page).toHaveURL(/feat=F3/);
  await expect(page.getByTestId("gate-G5")).toContainText("Lolos");
  await expect(page.getByTestId("verdict")).toContainText("Validasi dulu");
  await expect(page.getByTestId("kpis")).toContainText("8,7");
});

test("changing the configuration is fast and does not refetch", async ({ page }) => {
  await page.goto("/readiness");
  await page.locator("[data-hydrated]").waitFor();
  await openControlsIfMobile(page);
  let calls = 0;
  page.on("request", (r) => r.url().includes("/readiness") && calls++);
  const t0 = Date.now();
  await page.getByRole("radio", { name: /tanpa TTL/i }).click();
  await expect(page.getByTestId("verdict")).toContainText("Validasi dulu");
  const ms = Date.now() - t0;
  console.log(`NFR-02 switch ms: ${ms}`);
  expect(ms).toBeLessThan(300);
  expect(calls).toBe(0);
});

test("original data shows no alarm rate", async ({ page }) => {
  await page.goto("/readiness?data=A");
  await expect(page.getByTestId("kpis")).toContainText("tidak dihitung");
  await openControlsIfMobile(page);
  await expect(page.getByRole("slider")).toBeDisabled();
  await expect(page.getByTestId("verdict")).toBeVisible();
});

test("unavailable options are disabled with a reason", async ({ page }) => {
  await page.goto("/readiness?model=dt");
  await openControlsIfMobile(page);
  const r = page.getByRole("radio", { name: /tanpa TTL/i });
  await expect(r).toHaveAttribute("aria-disabled", "true");
  await expect(r).toHaveAttribute("title", "Tidak dieksperimenkan");
});

test("garbage query falls back to defaults", async ({ page }) => {
  await page.goto("/readiness?model=svm&budget=-5");
  await expect(page.getByTestId("verdict")).toContainText("Tidak siap");
  await openControlsIfMobile(page);
  await expect(page.getByRole("slider")).toHaveValue("10");
});

test("every KPI links to evidence", async ({ page }) => {
  await page.goto("/readiness");
  await expect(page.getByTestId("kpis").locator("a")).toHaveCount(4);
});

test("operator cannot sign off", async ({ page, context }) => {
  await context.addCookies([{ name: "role", value: "operator", url: "http://localhost:3000" }]);
  await page.goto("/readiness");
  await expect(page.getByRole("button", { name: "Setujui pilot" })).toHaveCount(0);
});

test("budget slider refetches once after a debounce and keeps the config", async ({ page }) => {
  await page.goto("/readiness");
  await page.locator("[data-hydrated]").waitFor();
  await openControlsIfMobile(page);
  const slider = page.getByRole("slider");
  await slider.focus();
  const reqs: string[] = [];
  page.on("request", (r) => r.url().includes("/readiness/all") && reqs.push(r.url()));
  await slider.press("ArrowRight");
  await slider.press("ArrowRight");
  await expect(page).toHaveURL(/budget=12/);
  expect(reqs).toHaveLength(1);
});

test("sidebar collapses with button and [ shortcut on desktop", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "collapse toggle is desktop-only");
  await page.goto("/readiness");
  await expect(page.getByTestId("sidebar")).toBeVisible();
  await page.getByTestId("sidebar-collapse").click();
  await expect(page.getByTestId("sidebar-toggle")).toBeVisible();
  await page.keyboard.press("[");
  await expect(page.getByTestId("sidebar-toggle")).toBeHidden();
});

test("last verdict is stored for the nav chip", async ({ page }) => {
  await page.goto("/readiness");
  await expect(page.getByTestId("verdict")).toBeVisible();
  await expect
    .poll(() => page.evaluate(() => JSON.parse(localStorage.getItem("nidd.lastVerdict") ?? "{}")))
    .toMatchObject({ verdict: "not_ready", model: "xgb" });
});

test.describe("sign-off and report (needs the API)", () => {
  test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");

  test("manager records a decision and the history shows the verdict", async ({ page }, info) => {
    const note = `cek ${info.project.name} ${Date.now()}`;
    await page.goto("/readiness");
    const box = page.getByTestId("signoff");
    await expect(box.getByText("Demo")).toBeVisible();
    await box.getByRole("textbox").fill(note);
    await box.getByRole("button", { name: "Minta validasi lokal" }).click();
    const hist = page.getByTestId("signoff-history");
    await expect(hist).toContainText(note);
    await expect(hist.locator("li").filter({ hasText: note })).toContainText("Tidak siap");
  });

  test("operator sees the history but no decision buttons", async ({ page, context }) => {
    await context.addCookies([{ name: "role", value: "operator", url: "http://localhost:3000" }]);
    await page.goto("/readiness");
    await expect(page.getByTestId("signoff")).toContainText("Hanya Manager");
    await expect(page.getByTestId("signoff").getByRole("button")).toHaveCount(0);
  });

  test("download JSON names the file after the cross key", async ({ page }) => {
    await page.goto("/readiness");
    const [dl] = await Promise.all([page.waitForEvent("download"), page.getByTestId("download-json").click()]);
    expect(dl.suggestedFilename()).toMatch(/^nidd-readiness-.*\.json$/);
    expect(dl.suggestedFilename()).toContain("xgb");
  });
});
