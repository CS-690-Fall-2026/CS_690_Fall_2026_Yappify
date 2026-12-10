import path from "node:path";

// Stryker runs tests from a copied project (`.stryker-tmp`), where the backend
// virtualenv does not exist. Point the Playwright webServer at the real one.
const backendDir = path.resolve(import.meta.dirname, "..", "backend");
const python = path.join(backendDir, ".venv", "bin", "python");

/** @type {import('@stryker-mutator/api/core').PartialStrykerOptions} */
export default {
  packageManager: "npm",
  mutate: [
    "src/audio/upload.ts",
    "src/utils/formatDuration.ts",
    "src/audio/constants.ts",
  ],
  testRunner: "command",
  commandRunner: {
    command: `YAPPIFY_BACKEND_DIR="${backendDir}" YAPPIFY_PYTHON="${python}" CI=1 npx playwright test --max-failures=1 tests/unit tests/property`,
  },
  concurrency: 1,
  // The whole suite takes ~60-65 s (webServer start included); the previous
  // 30 s budget would have recorded every mutant as a timeout kill.
  timeoutMS: 180000,
  cleanTempDir: "always",
  ignorePatterns: ["dist", "test-results", "playwright-report", ".stryker-tmp"],
  reporters: ["clear-text", "json"],
  jsonReporter: {
    fileName: "/tmp/stryker-mutation.json",
  },
};
