import { defineConfig } from "@playwright/test";

// The Python API is optional: set E2E_API=1 to start it (needed from Task 14 on).
// wake.spec.ts fakes /health with page.route and does not need it.
export default defineConfig({
  testDir: "./e2e",
  timeout: 45_000,
  use: { baseURL: "http://localhost:3000" },
  webServer: [
    ...(process.env.E2E_API
      ? [
          {
            command: "python -m uvicorn api.app.main:app --port 8000",
            cwd: "..",
            url: "http://localhost:8000/health",
            reuseExistingServer: true,
          },
        ]
      : []),
    {
      command: "npm run dev -- --port 3000",
      url: "http://localhost:3000",
      reuseExistingServer: true,
      timeout: 120_000,
    },
  ],
});
