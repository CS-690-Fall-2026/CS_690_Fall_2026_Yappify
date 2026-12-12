// Starts an isolated FastAPI test backend for Playwright (Final Milestone 5b).
//
// Usage: node scripts/test-backend.mjs <port>
//
// - Creates a fresh temporary directory and sets YAPPIFY_DB_PATH to a database
//   inside it BEFORE the backend process starts, because importing app.main
//   creates the database (backend/app/main.py `app = create_app()`).
// - Sets YAPPIFY_TEST_MODE=1 so the test-only POST /api/test/reset exists.
// - Sets YAPPIFY_TRANSCRIPTION_ENGINE=fake (S-11): never real Whisper inference in tests.
// - Refuses to use any path under backend/data/ (the developer database).
// - Removes only its own temporary directory when it exits.
// - Logs the FFmpeg, FFprobe and Python versions it runs with, and refuses to start below the
//   FFmpeg 9.1 floor the backend enforces (see docs/backend-design.md §11).

import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const FRONTEND_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
// Stryker runs Playwright from a copied project (`.stryker-tmp`), so allow the
// real backend directory (and interpreter) to be supplied explicitly.
const BACKEND_DIR = process.env.YAPPIFY_BACKEND_DIR
  ? path.resolve(process.env.YAPPIFY_BACKEND_DIR)
  : path.resolve(FRONTEND_DIR, "../backend");
const DEVELOPER_DATA_DIR = path.join(BACKEND_DIR, "data");

const port = Number(process.argv[2]);
if (!Number.isInteger(port) || port <= 0) {
  console.error("usage: node scripts/test-backend.mjs <port>");
  process.exit(2);
}

const python = process.env.YAPPIFY_PYTHON ?? path.join(BACKEND_DIR, ".venv", "bin", "python");
const tempDir = mkdtempSync(path.join(os.tmpdir(), "yappify-test-backend-"));
const dbPath = path.resolve(tempDir, "test.db");

const relativeToDeveloperData = path.relative(DEVELOPER_DATA_DIR, dbPath);
if (!relativeToDeveloperData.startsWith("..") && !path.isAbsolute(relativeToDeveloperData)) {
  console.error(`[test-backend] refusing to use ${dbPath}: it is inside backend/data/`);
  rmSync(tempDir, { recursive: true, force: true });
  process.exit(1);
}

function firstLine(command, args) {
  const result = spawnSync(command, args, { encoding: "utf8" });
  if (result.error) return `${command}: unavailable (${result.error.message})`;
  return `${result.stdout || result.stderr}`.split("\n")[0].trim();
}

function unusable(command) {
  // The backend refuses to start without both binaries, so say that here instead of letting
  // Playwright report a web-server timeout against a process that was never going to run.
  const result = spawnSync(command, ["-version"], { encoding: "utf8" });
  return result.error ? `${command}: ${result.error.message}` : null;
}

console.log(`[test-backend] ${firstLine("ffmpeg", ["-version"])}`);
console.log(`[test-backend] ${firstLine("ffprobe", ["-version"])}`);
console.log(`[test-backend] ${firstLine(python, ["--version"])}`);
console.log(`[test-backend] port ${port}, temporary database ${dbPath}`);

// FFmpeg 8.0.x decodes browser WebM/Opus correctly but logs `Error parsing Opus packet header.`,
// which the backend validator rejects; below the floor the app refuses to start. Report that here
// instead of leaving Playwright to time out on a web server that never came up.
const FFMPEG_FLOOR = [9, 1];

function decoderVersion(name) {
  const line = firstLine(name, ["-version"]);
  const match = /^(?:ffmpeg|ffprobe) version n?(\d+)\.(\d+)/.exec(line);
  return match ? [Number(match[1]), Number(match[2])] : null;
}

function belowFloor([major, minor]) {
  return major < FFMPEG_FLOOR[0] || (major === FFMPEG_FLOOR[0] && minor < FFMPEG_FLOOR[1]);
}

for (const name of ["ffmpeg", "ffprobe"]) {
  const missing = unusable(name);
  if (missing !== null) {
    console.error(`[test-backend] ${missing}; the backend requires FFmpeg and FFprobe 9.1 or newer on PATH.`);
    rmSync(tempDir, { recursive: true, force: true });
    process.exit(1);
  }
  const version = decoderVersion(name);
  if (version === null) {
    // Nightly/unknown builds cannot be ordered against the floor; the backend treats them as
    // unknown too, so report and continue rather than blocking the suite on a guess.
    console.warn(`[test-backend] ${name} version unknown; assuming it meets the ${FFMPEG_FLOOR.join(".")}+ floor`);
    continue;
  }
  if (belowFloor(version)) {
    console.error(
      `[test-backend] ${name} ${version.join(".")} is below the FFmpeg ${FFMPEG_FLOOR.join(".")}+ ` +
        "floor the backend requires; 8.0.x rejects every WebM/Opus recording. Install 9.1 or " +
        "newer first on PATH.",
    );
    rmSync(tempDir, { recursive: true, force: true });
    process.exit(1);
  }
}

let cleanedUp = false;
function cleanup() {
  if (cleanedUp) return;
  cleanedUp = true;
  rmSync(tempDir, { recursive: true, force: true });
}

const child = spawn(
  python,
  ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(port)],
  {
    cwd: BACKEND_DIR,
    stdio: "inherit",
    env: { ...process.env, YAPPIFY_DB_PATH: dbPath, YAPPIFY_TEST_MODE: "1", YAPPIFY_TRANSCRIPTION_ENGINE: "fake" },
  },
);

child.on("exit", (code, signal) => {
  cleanup();
  process.exit(code ?? (signal ? 1 : 0));
});

for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) {
  process.on(signal, () => {
    child.kill(signal);
  });
}
process.on("exit", cleanup);
