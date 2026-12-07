import { defineConfig, devices } from "@playwright/test";

/**
 * Characterization tests for the clip data module `frontend/src/data/clips.ts`.
 *
 * Deliverable 5a recorded the legacy in-memory module (baseline: commit
 * b9cd22438b29a788e8d78b764be765f2f0ddd32d). Deliverable 5b adapted the specs
 * to the backend-backed module, so this config starts an isolated FastAPI test
 * backend (temporary database, YAPPIFY_TEST_MODE=1) and a dedicated Vite
 * server on their own ports. The spec resets the backend before every test, so
 * tests run serially. This config is separate from `playwright.config.ts`, so
 * `npm test` does not run it.
 *
 * Run: cd frontend && npx playwright test -c playwright.characterization.config.ts
 */
const BACKEND_PORT = 8002;
const FRONTEND_PORT = 5175;

export default defineConfig({
  testDir: "../tests/characterization",
  fullyParallel: false,
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: `http://localhost:${FRONTEND_PORT}`,
    trace: "on-first-retry",
  },
  webServer: [
    {
      command: `node scripts/test-backend.mjs ${BACKEND_PORT}`,
      url: `http://127.0.0.1:${BACKEND_PORT}/api/health`,
      reuseExistingServer: false,
      timeout: 60_000,
      stdout: "pipe",
    },
    {
      command: `npm run dev -- --port ${FRONTEND_PORT} --strictPort`,
      url: `http://localhost:${FRONTEND_PORT}`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: { YAPPIFY_API_URL: `http://127.0.0.1:${BACKEND_PORT}` },
    },
  ],
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
