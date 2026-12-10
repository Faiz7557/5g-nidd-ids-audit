import { test, expect, type Page } from "@playwright/test";

test.describe("replay NOC", () => {
  test.skip(!process.env.E2E_API, "needs the Python API (E2E_API=1)");
  const API = `http://localhost:${process.env.E2E_PROD ? 8100 : 8000}`;
  const secs = async (page: Page) => {
    const [h, m, s] = ((await page.getByTestId("kpi").first().innerText()).match(/\d\d:\d\d:\d\d/)?.[0] ?? "00:00:00").split(":").map(Number);
    return h * 3600 + m * 60 + s;
  };
  const role = (page: Page, r: string) => page.context().addCookies([{ name: "role", value: r, url: page.url() || "http://localhost:3000" }]);
  const ensureControls = async (page: Page) => {
    if ((page.viewportSize()?.width ?? 1440) < 1024) {
      const sb = page.getByTestId("sidebar");
      const open = await sb.evaluate((el) => !el.hasAttribute("inert"));
      if (!open) await page.getByTestId("sidebar-toggle").click();
    }
  };
  const closeDrawerIfMobile = async (page: Page) => {
    if ((page.viewportSize()?.width ?? 1440) < 1024) {
      const sb = page.getByTestId("sidebar");
      const open = await sb.evaluate((el) => !el.hasAttribute("inert"));
      if (open) await page.getByTestId("sidebar-collapse").click();
    }
  };
  const fast = async (page: Page) => {
    await ensureControls(page);
    await page.getByRole("radio", { name: "60×" }).click();
    await closeDrawerIfMobile(page);
    await page.waitForTimeout(3000);
  };

  test("60x for 3 s fills the feed and advances the clock", async ({ page }) => {
    await page.goto("/replay");
    await fast(page);
    await expect(page.getByTestId("feed").locator("li").first()).toBeVisible();
    expect(await secs(page)).toBeGreaterThan(0);
  });

  test("switching to 46 features restarts from the beginning", async ({ page }) => {
    await page.goto("/replay");
    await ensureControls(page);
    await page.getByRole("radio", { name: /Tanpa TTL|Without TTL/ }).click();
    await fast(page);
    const before = await secs(page);
    expect(before).toBeGreaterThan(30);
    await ensureControls(page);
    await page.getByRole("radio", { name: /46 fitur|46 features/ }).click();
    await closeDrawerIfMobile(page);
    await expect.poll(() => secs(page)).toBeLessThan(before);
    expect(await secs(page)).toBeLessThan(30);
  });

  test("TTL toggle shows two numbers side by side from both summaries", async ({ page, request }) => {
    await page.goto("/replay");
    await page.getByRole("checkbox", { name: /TTL/ }).check();
    const w = page.getByTestId("ttl-with");
    const wo = page.getByTestId("ttl-without");
    await expect(w.getByTestId("syn-missed")).toBeVisible();
    await expect(wo.getByTestId("fa-hour")).toBeVisible();
    const f2 = await (await request.get(`${API}/replay/summary?model_id=xgb-F2-bs2`)).json();
    const syn = f2.per_class.find((c: { cls: string }) => c.cls === "SYNFlood").missed;
    await expect(w.getByTestId("syn-missed")).toHaveText(new Intl.NumberFormat("id-ID").format(syn));
  });

  test("operator can mark an alarm false and the triage summary goes up by 1", async ({ page }, info) => {
    await page.goto("/replay");
    await role(page, info.project.name === "mobile" ? "analyst" : "operator");
    await page.reload();
    await fast(page);
    await ensureControls(page);
    await page.getByRole("button", { name: /Jeda|Pause/ }).click();
    await closeDrawerIfMobile(page);
    const cell = page.getByTestId("triage-false");
    await expect(cell).not.toHaveText("–");
    const before = Number((await cell.innerText()).replace(/\D/g, ""));
    await page.getByTestId("feed").getByRole("button", { name: /Alarm palsu|False alarm/ }).first().click();
    await expect(cell).toHaveText(new Intl.NumberFormat("id-ID").format(before + 1));
  });

  test("manager sees no triage buttons", async ({ page }) => {
    await page.goto("/replay");
    await role(page, "manager");
    await page.reload();
    await fast(page);
    await expect(page.getByTestId("feed").locator("li").first()).toBeVisible();
    await expect(page.getByTestId("feed").getByRole("button", { name: /Alarm palsu|False alarm/ })).toHaveCount(0);
  });
});
