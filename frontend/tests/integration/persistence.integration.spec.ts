import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "../coverage-test";
import { makeWav } from "../rules/wav";

/**
 * Final Milestone 5b (S-1 / AC-01, S-7 / AC-07): persistence, error mapping,
 * unknown-outcome reconciliation and recording-save ordering of the
 * backend-backed clip data module and its UI callers.
 *
 * Runs against the isolated test backend (scripts/test-backend.mjs, temporary
 * database, YAPPIFY_TEST_MODE=1). Network faults are injected with
 * `page.route`: aborting before forwarding (the server never sees the request)
 * or forwarding with `route.fetch()` and then aborting (the server commits but
 * the browser sees a network failure).
 *
 * Every test waits for all of its own requests to settle, so no request from
 * one test can be committed after the next test's reset.
 */

const CLIPS_MODULE = "/src/data/clips.ts";
const MESSAGES = {
  confirm: "Please confirm that you own this audio or have permission to upload it.",
  format: "Unsupported audio format. Please select MP3, WAV, or M4A.",
  size: "Audio files must be 20 MB or smaller.",
  invalid: "This audio file could not be played or is invalid.",
  duration: "Audio clips must be 60 seconds or shorter.",
  failed: "The audio file could not be loaded. Please try again.",
} as const;
const UNCONFIRMED_UPLOAD = "We couldn't confirm whether your upload was saved.";
const SAVED_WITHOUT_AUDIO = "Your clip was saved, but its audio could not be loaded.";

const recordingInput = fileURLToPath(new URL("../acceptance/fixtures/tone.wav", import.meta.url));

test.use({
  permissions: ["microphone"],
  launchOptions: {
    args: [
      "--use-fake-ui-for-media-stream",
      "--use-fake-device-for-media-stream",
      `--use-file-for-fake-audio-capture=${recordingInput}`,
      "--autoplay-policy=no-user-gesture-required",
    ],
  },
});

test.beforeEach(async ({ page, request }) => {
  expect((await request.post("/api/test/reset")).status()).toBe(204);
  await page.goto("/");
  await expect(page.getByText("Loading saved clip…")).toHaveCount(0);
});

function wavFile(name: string, seconds: number) {
  return { name, mimeType: "audio/wav", buffer: makeWav(seconds) };
}

async function uploadViaUi(page: Page, name: string, seconds: number): Promise<void> {
  const confirm = page.getByLabel("I confirm that I own this audio or have permission to upload it");
  if (!(await confirm.isChecked())) await confirm.check();
  await page.locator('input[type="file"]').setInputFiles(wavFile(name, seconds));
  await expect(page.getByText("Checking audio…")).toHaveCount(0);
}

async function expectPlayableUpload(page: Page, name: string, seconds: number): Promise<void> {
  await expect(page.getByText(name, { exact: true })).toBeVisible();
  await expect(page.getByText(/^unpublished$/i)).toBeVisible();
  const audio = page.locator("section[aria-labelledby='upload-heading'] audio");
  await expect(audio).toHaveAttribute("src", /^blob:/);
  await expect
    .poll(() => audio.evaluate((el: HTMLAudioElement) => el.duration))
    .toBeCloseTo(seconds, 1);
}

test.describe("5b persistence: uploads (AC-07)", () => {
  test("an accepted upload survives a page reload, and Remove survives a reload", async ({ page }) => {
    await uploadViaUi(page, "persist.wav", 5);
    await expectPlayableUpload(page, "persist.wav", 5);

    await page.reload();
    await expectPlayableUpload(page, "persist.wav", 5);

    await page.getByRole("button", { name: "Remove" }).click();
    await expect(page.getByText("persist.wav", { exact: true })).toHaveCount(0);
    await page.reload();
    await expect(page.getByText("Loading saved clip…")).toHaveCount(0);
    await expect(page.getByText("persist.wav", { exact: true })).toHaveCount(0);
  });

  test("a server rejection keeps the existing clip on screen and on the server", async ({ page }) => {
    await uploadViaUi(page, "first.wav", 5);
    await expectPlayableUpload(page, "first.wav", 5);

    await page.route("**/api/uploads?*", (route) =>
      route.request().method() === "POST"
        ? route.fulfill({
            status: 422,
            contentType: "application/json",
            body: JSON.stringify({
              error: { code: "DURATION_LIMIT", message: MESSAGES.duration, details: null },
            }),
          })
        : route.continue(),
    );
    await uploadViaUi(page, "second.wav", 3);
    await expect(page.getByRole("alert")).toHaveText(MESSAGES.duration);
    await expectPlayableUpload(page, "first.wav", 5);
    await expect(page.getByText("second.wav", { exact: true })).toHaveCount(0);

    await page.unroute("**/api/uploads?*");
    await page.reload();
    await expectPlayableUpload(page, "first.wav", 5);
  });

  test("each API error code maps to the documented frontend error class and message", async ({ page }) => {
    const cases = [
      { status: 422, code: "OWNERSHIP_NOT_CONFIRMED", name: "OwnershipNotConfirmedError", message: MESSAGES.confirm },
      { status: 415, code: "UNSUPPORTED_FORMAT", name: "UnsupportedFormatError", message: MESSAGES.format },
      { status: 413, code: "FILE_TOO_LARGE", name: "FileSizeLimitError", message: MESSAGES.size },
      { status: 422, code: "INVALID_AUDIO", name: "InvalidAudioError", message: MESSAGES.invalid },
      { status: 422, code: "DURATION_LIMIT", name: "DurationLimitError", message: MESSAGES.duration },
      { status: 422, code: "VALIDATION_ERROR", name: "UploadFailedError", message: MESSAGES.failed },
      { status: 400, code: "UPLOAD_FAILED", name: "UploadFailedError", message: MESSAGES.failed },
      { status: 500, code: "STORAGE_FAILED", name: "UploadFailedError", message: MESSAGES.failed },
      { status: 503, code: "DECODER_UNAVAILABLE", name: "UploadFailedError", message: MESSAGES.failed },
      { status: 500, code: "INTERNAL_ERROR", name: "UploadFailedError", message: MESSAGES.failed },
    ];
    const wavBase64 = makeWav(5).toString("base64");

    for (const c of cases) {
      await page.route("**/api/uploads?*", (route) =>
        route.fulfill({
          status: c.status,
          contentType: "application/json",
          body: JSON.stringify({ error: { code: c.code, message: "server text", details: null } }),
        }),
      );
      const outcome = await page.evaluate(
        async ({ clipsPath, b64 }) => {
          const clips = await import(clipsPath);
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          const audio = new File([bytes], "tone.wav", { type: "audio/wav" });
          try {
            await clips.setUnpublishedClip(
              { audio, durationSeconds: 5, mimeType: "audio/wav", status: "unpublished" },
              "tone.wav",
              { ownershipConfirmed: true },
            );
            return { name: "resolved", message: "" };
          } catch (err) {
            return { name: (err as Error).name, message: (err as Error).message };
          }
        },
        { clipsPath: CLIPS_MODULE, b64: wavBase64 },
      );
      await page.unroute("**/api/uploads?*");
      expect(outcome, c.code).toEqual({ name: c.name, message: c.message });
    }
  });

  test("a request that never reached the server is reported as unconfirmed, never as saved or failed", async ({
    page,
  }) => {
    await uploadViaUi(page, "first.wav", 5);
    await expectPlayableUpload(page, "first.wav", 5);

    await page.route("**/api/uploads?*", (route) => route.abort("failed"));
    await uploadViaUi(page, "second.wav", 3);
    await expect(page.getByText(UNCONFIRMED_UPLOAD)).toBeVisible();
    await expect(page.getByRole("alert")).toHaveCount(0);
    await expectPlayableUpload(page, "first.wav", 5);

    // Checking again cannot prove the request will never commit, so the state
    // stays unconfirmed and the last confirmed clip stays on screen.
    await page.unroute("**/api/uploads?*");
    await page.getByRole("button", { name: "Check again" }).click();
    await expect(page.getByText("Checking audio…")).toHaveCount(0);
    await expect(page.getByText(UNCONFIRMED_UPLOAD)).toBeVisible();
    await expectPlayableUpload(page, "first.wav", 5);
  });

  test("a lost response after the server committed is reconciled as saved", async ({ page }) => {
    await uploadViaUi(page, "first.wav", 5);

    await page.route("**/api/uploads?*", async (route) => {
      await route.fetch(); // the server receives and commits the upload
      await route.abort("failed"); // the browser never sees the response
    });
    await uploadViaUi(page, "second.wav", 3);
    await expect(page.getByText(UNCONFIRMED_UPLOAD)).toHaveCount(0);
    await expectPlayableUpload(page, "second.wav", 3);
  });

  test("when the backend cannot be read after a lost response, Check again confirms it later", async ({ page }) => {
    let blockReads = false;
    await page.route("**/api/uploads?*", async (route) => {
      await route.fetch();
      blockReads = true;
      await route.abort("failed");
    });
    await page.route("**/api/uploads/current", (route) =>
      blockReads ? route.abort("failed") : route.continue(),
    );

    await uploadViaUi(page, "lost.wav", 5);
    await expect(page.getByText(UNCONFIRMED_UPLOAD)).toBeVisible();

    blockReads = false;
    await page.getByRole("button", { name: "Check again" }).click();
    await expect(page.getByText(UNCONFIRMED_UPLOAD)).toHaveCount(0);
    await expectPlayableUpload(page, "lost.wav", 5);
  });

  test("a saved upload whose audio cannot be downloaded is shown as saved, and Retry loads it", async ({ page }) => {
    let failAudio = true;
    await page.route("**/api/clips/*/audio", (route) =>
      failAudio ? route.abort("failed") : route.continue(),
    );

    await uploadViaUi(page, "noaudio.wav", 5);
    await expect(page.getByText(SAVED_WITHOUT_AUDIO)).toBeVisible();
    await expect(page.getByText("noaudio.wav", { exact: true })).toBeVisible();
    await expect(page.getByText("Duration: 0:05")).toBeVisible();
    await expect(page.locator("section[aria-labelledby='upload-heading'] audio")).toHaveCount(0);

    failAudio = false;
    await page.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText(SAVED_WITHOUT_AUDIO)).toHaveCount(0);
    await expectPlayableUpload(page, "noaudio.wav", 5);
  });

  test("shows a loading state while the saved clip loads, and an alert if loading fails", async ({ page }) => {
    await page.route("**/api/uploads/current", async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 800));
      await route.continue();
    });
    await page.reload();
    await expect(page.getByText("Loading saved clip…")).toBeVisible();
    await expect(page.getByText("Loading saved clip…")).toHaveCount(0);
    await page.unroute("**/api/uploads/current");

    await page.route("**/api/uploads/current", (route) =>
      route.fulfill({
        status: 500,
        contentType: "application/json",
        body: JSON.stringify({ error: { code: "STORAGE_FAILED", message: MESSAGES.failed, details: null } }),
      }),
    );
    await page.reload();
    await expect(page.getByRole("alert")).toHaveText(MESSAGES.failed);
  });
});

test.describe("5b persistence: recordings (AC-01)", () => {
  async function recordOnce(page: Page): Promise<void> {
    await page.getByRole("button", { name: /^record/i }).click();
    const stop = page.getByRole("button", { name: /^stop/i });
    await expect(stop).toBeEnabled();
    await page.waitForTimeout(1_500);
    await stop.click();
    await expect(page.getByRole("button", { name: /play/i })).toBeEnabled();
  }

  test("a completed recording is saved and is playable after a reload", async ({ page }) => {
    await recordOnce(page);
    await expect(page.getByText("Recording saved.")).toBeVisible({ timeout: 15_000 });

    await page.reload();
    await expect(page.getByRole("button", { name: /play/i })).toBeEnabled();
    await expect(page.locator(".playback-section audio")).toHaveAttribute("src", /^blob:/);
    await expect(page.getByText(/^Duration: \d+\.\ds$/)).toBeVisible();
  });

  test("a rejected save keeps local playback and says the recording was not saved", async ({ page }) => {
    await page.route("**/api/recordings", (route) =>
      route.request().method() === "POST"
        ? route.fulfill({
            status: 422,
            contentType: "application/json",
            body: JSON.stringify({
              error: { code: "INVALID_AUDIO", message: MESSAGES.invalid, details: { reason: "UNDECODABLE" } },
            }),
          })
        : route.continue(),
    );
    await recordOnce(page);
    await expect(page.getByText("Recording not saved. You can still play it here.")).toBeVisible();
    await expect(page.getByRole("button", { name: /play/i })).toBeEnabled();
    await expect(page.locator(".playback-section audio")).toHaveAttribute("src", /^blob:/);
  });

  test("saves from one tab are serialized: the second POST starts only after the first finished", async ({
    page,
  }) => {
    const events: string[] = [];
    let posts = 0;
    await page.route("**/api/recordings", async (route) => {
      if (route.request().method() !== "POST") return route.continue();
      const n = ++posts;
      events.push(`start-${n}`);
      if (n === 1) await new Promise((resolve) => setTimeout(resolve, 700));
      const response = await route.fetch();
      events.push(`finish-${n}`);
      await route.fulfill({ response });
    });

    const out = await page.evaluate(
      async ({ clipsPath, first, second }) => {
        const clips = await import(clipsPath);
        const toBlob = (b64: string) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          return new Blob([bytes], { type: "audio/wav" });
        };
        const a = toBlob(first);
        const b = toBlob(second);
        const p1 = clips.saveRecordingClip({ audio: a, durationSeconds: 3, mimeType: "audio/wav" });
        const p2 = clips.saveRecordingClip({ audio: b, durationSeconds: 5, mimeType: "audio/wav" });
        const [s1, s2] = await Promise.all([p1, p2]);
        const current = await clips.getCurrentRecordingClip();
        const same = async (x: Blob, y: Blob) =>
          JSON.stringify(Array.from(new Uint8Array(await x.arrayBuffer()))) ===
          JSON.stringify(Array.from(new Uint8Array(await y.arrayBuffer())));
        return {
          ids: [s1.id, s2.id],
          currentId: current?.id ?? null,
          currentIsSecond: current ? await same(current.audio, b) : false,
        };
      },
      { clipsPath: CLIPS_MODULE, first: makeWav(3).toString("base64"), second: makeWav(5).toString("base64") },
    );

    expect(events).toEqual(["start-1", "finish-1", "start-2", "finish-2"]);
    expect(out.currentId).toBe(out.ids[1]);
    expect(out.currentIsSecond).toBe(true);
  });

  test("an unconfirmed save keeps newer saves unsent; an inconclusive check never releases them", async ({
    page,
  }) => {
    let posts = 0;
    await page.route("**/api/recordings", (route) => {
      if (route.request().method() !== "POST") return route.continue();
      posts++;
      // The first request never reaches the server.
      return posts === 1 ? route.abort("failed") : route.continue();
    });

    const out = await page.evaluate(
      async ({ clipsPath, first, second }) => {
        const clips = await import(clipsPath);
        const toBlob = (b64: string) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          return new Blob([bytes], { type: "audio/wav" });
        };
        let unknown: { name: string; check: () => Promise<unknown> } | null = null;
        try {
          await clips.saveRecordingClip({ audio: toBlob(first), durationSeconds: 3, mimeType: "audio/wav" });
        } catch (err) {
          unknown = err as typeof unknown;
        }
        if (!unknown) return { error: "first save did not fail" };

        let secondSettled = false;
        void clips
          .saveRecordingClip({ audio: toBlob(second), durationSeconds: 5, mimeType: "audio/wav" })
          .finally(() => {
            secondSettled = true;
          });
        await new Promise((resolve) => setTimeout(resolve, 1_000));
        const settledWhileBlocked = secondSettled;

        let checkName = "resolved";
        try {
          await unknown.check();
        } catch (err) {
          checkName = (err as Error).name;
        }
        await new Promise((resolve) => setTimeout(resolve, 1_000));
        return {
          firstName: unknown.name,
          settledWhileBlocked,
          checkName,
          settledAfterInconclusiveCheck: secondSettled,
          current: (await clips.getCurrentRecordingClip())?.id ?? null,
        };
      },
      { clipsPath: CLIPS_MODULE, first: makeWav(3).toString("base64"), second: makeWav(5).toString("base64") },
    );

    expect(out).toEqual({
      firstName: "RecordingOutcomeUnknownError",
      settledWhileBlocked: false,
      checkName: "RecordingOutcomeUnknownError",
      settledAfterInconclusiveCheck: false,
      current: null,
    });
    // Only the aborted first request was ever sent; the newer one stays unsent.
    expect(posts).toBe(1);
  });

  test("a blocked queue is released only when check() confirms the earlier save", async ({ page }) => {
    let posts = 0;
    let blockReads = false;
    await page.route("**/api/recordings", async (route) => {
      if (route.request().method() !== "POST") return route.continue();
      posts++;
      if (posts === 1) {
        await route.fetch(); // the server commits the first recording
        blockReads = true; // and the immediate reconciliation cannot read it
        await route.abort("failed");
        return;
      }
      await route.continue();
    });
    await page.route("**/api/recordings/current", (route) =>
      blockReads ? route.abort("failed") : route.continue(),
    );

    const unblockReads = async () => {
      blockReads = false;
    };
    await page.exposeFunction("__unblockReads", unblockReads);

    const out = await page.evaluate(
      async ({ clipsPath, first, second }) => {
        const clips = await import(clipsPath);
        const toBlob = (b64: string) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
          return new Blob([bytes], { type: "audio/wav" });
        };
        const b = toBlob(second);
        let unknown: { name: string; check: () => Promise<{ id: string }> } | null = null;
        try {
          await clips.saveRecordingClip({ audio: toBlob(first), durationSeconds: 3, mimeType: "audio/wav" });
        } catch (err) {
          unknown = err as typeof unknown;
        }
        if (!unknown) return { error: "first save was confirmed immediately" };

        let secondSettled = false;
        const p2 = clips
          .saveRecordingClip({ audio: b, durationSeconds: 5, mimeType: "audio/wav" })
          .finally(() => {
            secondSettled = true;
          });
        await new Promise((resolve) => setTimeout(resolve, 1_000));
        const settledWhileBlocked = secondSettled;

        await (window as unknown as { __unblockReads: () => Promise<void> }).__unblockReads();
        const confirmed = await unknown.check();
        const saved = await p2;
        const current = await clips.getCurrentRecordingClip();
        const same = async (x: Blob, y: Blob) =>
          JSON.stringify(Array.from(new Uint8Array(await x.arrayBuffer()))) ===
          JSON.stringify(Array.from(new Uint8Array(await y.arrayBuffer())));
        return {
          firstName: unknown.name,
          settledWhileBlocked,
          secondNewer: Number(saved.id.slice(5)) > Number(confirmed.id.slice(5)),
          currentIsSecond: current !== null && current.id === saved.id && (await same(current.audio, b)),
        };
      },
      { clipsPath: CLIPS_MODULE, first: makeWav(3).toString("base64"), second: makeWav(5).toString("base64") },
    );

    expect(out).toEqual({
      firstName: "RecordingOutcomeUnknownError",
      settledWhileBlocked: false,
      secondNewer: true,
      currentIsSecond: true,
    });
    expect(posts).toBe(2);
  });

  test("a recording whose response was lost after the server committed is confirmed, not blocked", async ({
    page,
  }) => {
    await page.route("**/api/recordings", async (route) => {
      if (route.request().method() !== "POST") return route.continue();
      await route.fetch();
      await route.abort("failed");
    });
    const out = await page.evaluate(
      async ({ clipsPath, b64 }) => {
        const clips = await import(clipsPath);
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        try {
          const saved = await clips.saveRecordingClip({
            audio: new Blob([bytes], { type: "audio/wav" }),
            durationSeconds: 1,
            mimeType: "audio/wav",
          });
          return { ok: true, mimeType: saved.mimeType, durationSeconds: saved.durationSeconds };
        } catch (err) {
          return { ok: false, name: (err as Error).name };
        }
      },
      { clipsPath: CLIPS_MODULE, b64: makeWav(5).toString("base64") },
    );
    expect(out).toEqual({ ok: true, mimeType: "audio/wav", durationSeconds: 5 });
  });
});
