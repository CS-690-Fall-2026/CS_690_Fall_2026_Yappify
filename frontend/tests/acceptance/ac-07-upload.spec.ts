import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";

/**
 * Chromium needs to start playback without a user gesture because this test
 * drives play() directly; the flag is declared here, not in
 * playwright.config.ts, so it applies to this spec only.
 */
test.use({
  launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] },
});

/**
 * AC-7 (story S-7), from docs/design/S-7.md section 9 and docs/backlog.md 4d.
 * Decisions cited: 4 (formats), 5 (duration bound), 13 (ownership
 * confirmation), 14-15 (result shape), 16 (playback must load real metadata).
 *
 * Given the user has an audio file in a format permitted by
 * SUPPORTED_AUDIO_FORMATS and within MAX_CLIP_DURATION, and has confirmed that
 * they own the audio or have permission to upload it,
 * When the user selects that file for upload,
 * Then Yappify displays the uploaded audio as a playable clip.
 *
 * Surface v2 (2026-12-10): the app is tabbed and uploading publishes. The test
 * signs in, opens Upload Clip, and keeps every behavioural assertion -
 * unchecked ownership confirmation, accessible file input, file name and
 * duration shown, real metadata, playback works - then verifies the clip was
 * published instead of asserting the retired "unpublished" staging state.
 *
 * Fixture: 5-second 48 kHz PCM WAV, inside decision 5's 60-second bound.
 */
const fixture = fileURLToPath(new URL("./fixtures/tone.wav", import.meta.url));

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

test("test_ac7_valid_audio_upload_displays_playback", async ({ page }) => {
  await signUp(page, "ac7_uploader");
  await openUploadTab(page);

  // Decision 13: unchecked by default, required before a file is accepted.
  const confirm = page.getByLabel(
    "I confirm that I own this audio or have permission to upload it",
  );
  await expect(confirm).not.toBeChecked();
  await confirm.check();

  const fileInput = page.locator('input[type="file"]');
  await expect(fileInput).toHaveAccessibleName(/.+/);
  await fileInput.setInputFiles(fixture);

  // Decision 15: the selected clip shows its file name and duration.
  await expect(page.getByText("tone.wav")).toBeVisible();
  await expect(page.getByText("0:05")).toBeVisible();

  const audio = page.locator("audio").first();
  await expect(audio).toBeVisible();

  // Decision 16: real metadata, not just the presence of a player element.
  await page.waitForFunction(() => {
    const el = document.querySelector("audio") as HTMLAudioElement | null;
    return (
      !!el &&
      el.readyState >= HTMLMediaElement.HAVE_METADATA &&
      Number.isFinite(el.duration) &&
      Math.abs(el.duration - 5) < 0.05
    );
  });
  expect(
    await audio.evaluate(async (el: HTMLAudioElement) => {
      await el.play();
      const playing = !el.paused;
      el.pause();
      return playing;
    }),
  ).toBe(true);

  // Surface v2: publishing replaces the retired "unpublished" staging state.
  await page.getByRole("button", { name: "Publish Clip" }).click();
  await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();
  await expect(page.getByText(/Uploaded "tone"/)).toBeVisible();
});
