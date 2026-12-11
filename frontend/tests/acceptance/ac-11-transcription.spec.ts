import { fileURLToPath } from "node:url";
import { expect, test, type Locator, type Page } from "@playwright/test";

/**
 * AC-11 (story S-11, automatic transcription), from docs/design/S-11.md §7.2 and §9.
 *
 * The Playwright backend runs YAPPIFY_TRANSCRIPTION_ENGINE=fake (scripts/test-backend.mjs), so no
 * Whisper model is loaded. Outcomes are scripted through the test-mode route
 * POST /api/test/transcription-script; with no script, a non-silent clip is transcribed as
 * "This is an automatic transcription." in English.
 */
const fixture = fileURLToPath(new URL("./fixtures/tone.wav", import.meta.url));
const FAKE_TEXT = "This is an automatic transcription.";

async function signUp(page: Page, username: string): Promise<void> {
  await page.goto("/");
  await page.getByRole("button", { name: "Sign In" }).first().click();
  await page.getByRole("tab", { name: "Create Account" }).click();
  await page.getByLabel("Username *").fill(username);
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();
}

async function publishTone(page: Page): Promise<Locator> {
  await page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("button", { name: "Upload Clip" })
    .click();
  await page.getByLabel("I confirm that I own this audio or have permission to upload it").check();
  await page.locator('input[type="file"]').setInputFiles(fixture);
  await page.getByRole("button", { name: "Publish Clip" }).click();
  await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();
  return page.getByRole("region", { name: "Automatic transcription" }).first();
}

async function scriptFake(page: Page, ...outcomes: Record<string, unknown>[]): Promise<void> {
  const resp = await page.request.post("/api/test/transcription-script", { data: { outcomes } });
  expect(resp.status()).toBe(204);
}

test("test_ac11_transcription_displayed_under_player", async ({ page }) => {
  await signUp(page, "ac11_viewer");
  const panel = await publishTone(page);
  await expect(panel.getByText(FAKE_TEXT)).toBeVisible({ timeout: 15_000 });
  await expect(panel.getByText("Language: en")).toBeVisible();

  // The panel sits under the clip's player, inside the same card.
  const card = page.locator(".clip-card").filter({ has: panel }).first();
  const playerBox = await card.locator(".clip-player-box").boundingBox();
  const panelBox = await panel.boundingBox();
  expect(playerBox && panelBox && panelBox.y >= playerBox.y + playerBox.height - 1).toBeTruthy();
});

test("test_ac11_states_displayed", async ({ page }) => {
  await signUp(page, "ac11_states");
  await scriptFake(page, { delaySeconds: 3, text: "Slow but finished." });
  const panel = await publishTone(page);
  await expect(panel.getByText(/Transcription pending…|Transcribing…/)).toBeVisible();
  await expect(panel.getByText("Slow but finished.")).toBeVisible({ timeout: 20_000 });

  // Silent audio is reported as no speech rather than as a failure.
  await scriptFake(page, { noSpeech: true });
  await page.goto("/");
  const silentPanel = await publishTone(page);
  await expect(silentPanel.getByText("No speech detected.")).toBeVisible({ timeout: 15_000 });

  // Engine off: one non-polling line, never an endless pending state.
  await page.route("**/api/clips/*/transcription", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        clipId: "clip-1", status: "disabled", text: null, noSpeech: false, language: null,
        languageProbability: null, model: null, error: null, attempts: 0, updatedAt: null, completedAt: null,
      }),
    }),
  );
  await page.reload();
  await page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("button", { name: /My Clips/ })
    .click();
  await expect(
    page.getByText("Automatic transcription is turned off on this server.").first(),
  ).toBeVisible();
  await expect(page.getByText(/Transcription pending…|Transcribing…/)).toHaveCount(0);
});

test("test_ac11_copy_transcription", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await signUp(page, "ac11_copier");
  const panel = await publishTone(page);
  await expect(panel.getByText(FAKE_TEXT)).toBeVisible({ timeout: 15_000 });
  await panel.getByRole("button", { name: "Copy text" }).click();
  await expect(panel.getByRole("button", { name: "Copied" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(FAKE_TEXT);
});

test("test_ac11_retry_failed_transcription", async ({ page }) => {
  await signUp(page, "ac11_retrier");
  await scriptFake(page, { failWith: "INFERENCE_FAILED" });
  const panel = await publishTone(page);
  await expect(panel.getByText("Transcription failed: Transcription failed. Please try again.")).toBeVisible({
    timeout: 15_000,
  });
  await panel.getByRole("button", { name: "Retry" }).click();
  await expect(panel.getByText(FAKE_TEXT)).toBeVisible({ timeout: 15_000 });
  await expect(panel.getByRole("button", { name: "Retry" })).toHaveCount(0);
});
