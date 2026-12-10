import { tmpdir } from "node:os";
import { join } from "node:path";
import { defineConfig, devices } from "@playwright/test";

// The Python API is optional: set E2E_API=1 to start it (needed from Task 14 on).
// wake.spec.ts fakes /health with page.route and does not need it.
// E2E_PROD=1 tests a production build (web 3100, API 8100, own CORS): timing targets (NFR-02) are only
// meaningful there, the dev server is unoptimised and slows down under machine load.
const prod = !!process.env.E2E_PROD;
const webPort = prod ? 3100 : 3000;
const apiPort = prod ? 8100 : 8000;
const apiUrl = `http://localhost:${apiPort}`;

const web = prod
  ? {
      command: `npm run build && npm run start -- --port ${webPort}`,
      env: { NEXT_PUBLIC_API_URL: apiUrl, API_URL: apiUrl },
      reuseExistingServer: false,
      timeout: 240_000,
    }
  : { command: `npm run dev -- --port ${webPort}`, reuseExistingServer: true, timeout: 120_000 };

export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  // A service worker (prod build) would hide /health from page.route, which wake.spec fakes.
  use: { baseURL: `http://localhost:${webPort}`, serviceWorkers: "block" },
  projects: [
    { name: "desktop", use: { viewport: { width: 1440, height: 900 } } },
    {
      name: "mobile",
      // Chromium engine with a 375x812 touch viewport (no WebKit download needed).
      use: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true, userAgent: devices["Pixel 5"].userAgent },
    },
  ],
  webServer: [
    ...(process.env.E2E_API
      ? [
          {
            command: `python -m uvicorn api.app.main:app --port ${apiPort}`,
            cwd: "..",
            // Fresh app.db per run: triage/sign-off rows from earlier runs must not leak into the counts.
            env: { CORS_ORIGINS: `http://localhost:${webPort}`, APP_DB: join(tmpdir(), `nidd-e2e-${process.pid}-${Date.now()}.db`) },
            url: `${apiUrl}/health`,
            reuseExistingServer: false,
          },
        ]
      : []),
    { ...web, url: `http://localhost:${webPort}` },
  ],
});
