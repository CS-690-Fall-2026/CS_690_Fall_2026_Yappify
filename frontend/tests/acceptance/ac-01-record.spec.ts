import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";

/**
 * Chromium records from tests/fixtures/tone.wav instead of a physical
 * microphone. The fixture is the recording input for this test only:
 * `launchOptions` is a browser-level setting, so it is declared here rather
 * than in playwright.config.ts, where it would silently apply to every test.
 *
 * Recording length is Record-to-Stop, not the fixture length: the file is the
 * audio source the fake device keeps streaming. The 5-second fixture means the
 * stream never runs dry inside a normal test.
 */
const recordingInput = fileURLToPath(
  new URL("./fixtures/tone.wav", import.meta.url),
);

test.use({
  permissions: ["microphone"],
  launchOptions: {
    args: [
      "--use-fake-ui-for-media-stream",
      "--use-fake-device-for-media-stream",
      `--use-file-for-fake-audio-capture=${recordingInput}`,
    ],
  },
});

/**
 * AC-1 (story S-1), from docs/design/S-1.md section 9.
 *
 * AC-1: Given the user has granted microphone permission and is on the
 * recording screen, When the user presses Record and then Stop, Then Yappify
 * displays a completed recording with an available playback control.
 *
 * Surface v2 (2026-12-10): the app is tabbed and publish requires an account,
 * so the test signs in and opens the Upload Clip tab first. The behavioural
 * assertions are unchanged: Stop becomes enabled, a Play control is available,
 * and the playback element is a blob URL.
 */
async function signUp(page: Page, username: string): Promise<void> {
  await page.goto("/");
  await page.getByRole("button", { name: "Sign In" }).first().click();
  await page.getByRole("tab", { name: "Create Account" }).click();
  await page.getByLabel("Username *").fill(username);
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();
}

async function openUploadTab(page: Page): Promise<void> {
  await page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("button", { name: "Upload Clip" })
    .click();
}

test("test_ac1_record_and_stop_displays_playback", async ({ page }) => {
  test.info().annotations.push({ type: "mock-audio", description: recordingInput });

  await signUp(page, "ac1_recorder");
  await openUploadTab(page);
  await page.getByRole("tab", { name: "Record Audio" }).click();

  await page.getByRole("button", { name: /start recording/i }).click();

  const stop = page.getByRole("button", { name: /stop recording/i });
  await expect(stop).toBeEnabled();
  await stop.click();

  const playback = page.getByRole("button", { name: /^play$/i });
  await expect(playback).toBeVisible();
  await expect(playback).toBeEnabled();

  await expect(page.locator("audio").first()).toHaveAttribute("src", /^blob:/);
});
