import { defineConfig } from "@playwright/test";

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
  use: { baseURL: `http://localhost:${webPort}` },
  webServer: [
    ...(process.env.E2E_API
      ? [
          {
            command: `python -m uvicorn api.app.main:app --port ${apiPort}`,
            cwd: "..",
            env: { CORS_ORIGINS: `http://localhost:${webPort}` },
            url: `${apiUrl}/health`,
            reuseExistingServer: !prod,
          },
        ]
      : []),
    { ...web, url: `http://localhost:${webPort}` },
  ],
});
