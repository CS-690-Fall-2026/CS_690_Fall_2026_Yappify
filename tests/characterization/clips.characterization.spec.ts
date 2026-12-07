/**
 * Characterization tests for the clip data module `frontend/src/data/clips.ts`
 * (S-7 / AC-07; S-1 / AC-01).
 *
 * History:
 * - Deliverable 5a recorded the legacy synchronous in-memory module as-is
 *   (38 tests, all green). That baseline is preserved in git at commit
 *   b9cd22438b29a788e8d78b764be765f2f0ddd32d (`git show b9cd224:tests/characterization/clips.characterization.spec.ts`).
 * - Deliverable 5b replaced the module with calls to the backend API
 *   (docs/backend-design.md §5). The functions became asynchronous and
 *   changed shape, so these tests were adapted in the same commit (explicitly
 *   authorized for 5b only). Every legacy test ID is kept. Each test is now
 *   labelled with its mapping category; FINAL.md §6 lists the full mapping and
 *   reasons:
 *     R = retained behavior (same assertion, awaited)
 *     C = intentional change (assertion updated to the approved behavior)
 *     B = legacy bug or limitation now verified absent (CH-01 … CH-05)
 *     I = inapplicable legacy behavior, replaced by a meaningful test
 *   CR-1 … CR-6 are new tests for the new interface.
 *
 * Fixtures: real mono 16-bit PCM WAVs from `frontend/tests/rules/wav.ts`
 * (8 kHz, so durations are exact). Every invalid-input test changes one
 * property of an otherwise valid request, seeds a valid clip first, and
 * asserts both the specific error class and that the stored clip is unchanged.
 *
 * Execution: Chromium against a dedicated Vite server that proxies `/api` to
 * an isolated test backend (temporary database, YAPPIFY_TEST_MODE=1), started
 * by `frontend/playwright.characterization.config.ts`. Every test resets the
 * backend first and awaits all of its own requests, so tests are independent.
 *   cd frontend && npx playwright test -c playwright.characterization.config.ts
 */
import { expect, test, type Page } from "../../frontend/tests/coverage-test";
import { makeWav } from "../../frontend/tests/rules/wav";

const CLIPS_MODULE = "/src/data/clips.ts";
const CLIP_ID = /^clip-[1-9][0-9]*$/;
const SEVEN_KEYS = ["audio", "durationSeconds", "fileName", "id", "mimeType", "ownerId", "status"];
const WAV5 = makeWav(5).toString("base64");
const WAV3 = makeWav(3).toString("base64");

/** Shape of the helpers installed on `window.__char` (functions run in the browser). */
interface ClipMeta {
  id: string;
  ownerId: string;
  fileName: string;
  durationSeconds: number;
  mimeType: string;
  status: string;
}
interface Snapshot extends ClipMeta {
  sha: string;
}
interface CharHelpers {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  clips: any;
  b64: { wav5: string; wav3: string };
  makeFile: (b64?: string, name?: string, type?: string) => File;
  makeResult: (overrides?: Record<string, unknown>) => Record<string, unknown> & { audio: Blob };
  upload: (result: unknown, fileName?: string) => Promise<ClipMeta & { audio: Blob }>;
  digest: (blob: Blob) => Promise<string>;
  meta: (clip: ClipMeta) => ClipMeta;
  snapshot: () => Promise<Snapshot | null>;
  errorName: (p: Promise<unknown>) => Promise<string>;
  num: (id: string) => number;
}

async function installHelpers(page: Page): Promise<void> {
  await page.evaluate(
    async ({ modPath, wav5, wav3 }) => {
      const clips = await import(modPath);
      const toBytes = (b64: string) => {
        const bin = atob(b64);
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return bytes;
      };
      const makeFile = (b64 = wav5, name = "tone.wav", type = "audio/wav") =>
        new File([toBytes(b64)], name, { type });
      const makeResult = (overrides: Record<string, unknown> = {}) => ({
        audio: makeFile(),
        durationSeconds: 5,
        mimeType: "audio/wav",
        status: "unpublished",
        ...overrides,
      });
      const upload = (result: unknown, fileName = "tone.wav") =>
        clips.setUnpublishedClip(result, fileName, { ownershipConfirmed: true });
      const digest = async (blob: Blob) =>
        Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", await blob.arrayBuffer())))
          .map((b) => b.toString(16).padStart(2, "0"))
          .join("");
      const meta = (c: Record<string, unknown>) => ({
        id: c.id,
        ownerId: c.ownerId,
        fileName: c.fileName,
        durationSeconds: c.durationSeconds,
        mimeType: c.mimeType,
        status: c.status,
      });
      const snapshot = async () => {
        const c = await clips.getUnpublishedClip();
        return c ? { ...meta(c), sha: await digest(c.audio) } : null;
      };
      const errorName = async (p: Promise<unknown>) => {
        try {
          await p;
          return "resolved";
        } catch (err) {
          return (err as Error).name;
        }
      };
      const num = (id: string) => Number(/^clip-(\d+)$/.exec(id)?.[1] ?? NaN);
      (window as unknown as { __char: unknown }).__char = {
        clips,
        b64: { wav5, wav3 },
        makeFile,
        makeResult,
        upload,
        digest,
        meta,
        snapshot,
        errorName,
        num,
      };
    },
    { modPath: CLIPS_MODULE, wav5: WAV5, wav3: WAV3 },
  );
}

test.beforeEach(async ({ page, request }) => {
  expect((await request.post("/api/test/reset")).status()).toBe(204);
  await page.goto("/");
  await installHelpers(page);
});

/** Runs `fn` in the browser with the helpers (and an optional JSON argument). `fn` must be self-contained. */
function inBrowser<R, A = undefined>(
  page: Page,
  fn: (h: CharHelpers, arg: A) => R | Promise<R>,
  arg?: A,
): Promise<R> {
  return page.evaluate(`(${fn.toString()})(window.__char, ${JSON.stringify(arg ?? null)})`) as Promise<R>;
}

/** Counts requests to `/api/` made while `action` runs. */
async function countApiRequests(page: Page, action: () => Promise<unknown>): Promise<number> {
  let count = 0;
  const listener = (req: { url: () => string }) => {
    if (new URL(req.url()).pathname.startsWith("/api/")) count++;
  };
  page.on("request", listener);
  try {
    await action();
  } finally {
    page.off("request", listener);
  }
  return count;
}

// ---------------------------------------------------------------------------
// getCurrentUser() — backend E2 (OQ-12)
// ---------------------------------------------------------------------------
test.describe("characterization: getCurrentUser()", () => {
  test("GU-1 [R] 5b behavior: resolves exactly the mock user { id: 'user-1', displayName: 'Demo User' }", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips }) => {
      const user = await clips.getCurrentUser();
      return { user, keys: Object.keys(user).sort() };
    });
    expect(out.user).toEqual({ id: "user-1", displayName: "Demo User" });
    expect(out.keys).toEqual(["displayName", "id"]);
  });

  test("GU-2 [R] 5b behavior: repeated calls resolve equal but distinct objects", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips }) => {
      const a = await clips.getCurrentUser();
      const b = await clips.getCurrentUser();
      return { a, b, same: a === b };
    });
    expect(out.a).toEqual(out.b);
    expect(out.same).toBe(false);
  });

  test("GU-3 [R] 5b behavior: resolved copy is mutable and mutating it does not affect later calls", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips }) => {
      const first = (await clips.getCurrentUser()) as Record<string, unknown>;
      const frozen = Object.isFrozen(first);
      first.id = "user-2";
      first.displayName = "Hacked";
      first.extra = true;
      return { frozen, mutated: { ...first }, next: await clips.getCurrentUser() };
    });
    expect(out.frozen).toBe(false);
    expect(out.mutated).toEqual({ id: "user-2", displayName: "Hacked", extra: true });
    expect(out.next).toEqual({ id: "user-1", displayName: "Demo User" });
  });

  test("GU-4 [R] 5b behavior: extra runtime arguments are ignored", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips }) => clips.getCurrentUser("user-2", null, { id: "x" }));
    expect(out).toEqual({ id: "user-1", displayName: "Demo User" });
  });

  test("GU-5 [R] 5b behavior: result is independent of empty, populated, and removed store states", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload }) => {
      const empty = await clips.getCurrentUser();
      await upload(makeResult());
      const populated = await clips.getCurrentUser();
      await clips.removeUnpublishedClip();
      const removed = await clips.getCurrentUser();
      return { empty, populated, removed };
    });
    const expected = { id: "user-1", displayName: "Demo User" };
    expect(out.empty).toEqual(expected);
    expect(out.populated).toEqual(expected);
    expect(out.removed).toEqual(expected);
  });
});

// ---------------------------------------------------------------------------
// setUnpublishedClip(result, fileName, options) — backend E3 + E8
// ---------------------------------------------------------------------------
test.describe("characterization: setUnpublishedClip() normal input", () => {
  test("SU-1 [C] 5b behavior: valid 5 s WAV resolves 7 keys with a server id, owner, file name, measured duration and stored Blob", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, upload }) => {
      const clip = await upload(makeResult(), "tone.wav");
      return {
        keys: Object.keys(clip).sort(),
        id: clip.id,
        ownerId: clip.ownerId,
        fileName: clip.fileName,
        durationSeconds: clip.durationSeconds,
        mimeType: clip.mimeType,
        status: clip.status,
        audioIsBlob: clip.audio instanceof Blob,
      };
    });
    expect(out.keys).toEqual(SEVEN_KEYS);
    expect(out.id).toMatch(CLIP_ID);
    expect(out.ownerId).toBe("user-1");
    expect(out.fileName).toBe("tone.wav");
    expect(out.durationSeconds).toBeCloseTo(5, 6);
    expect(out.mimeType).toBe("audio/wav");
    expect(out.status).toBe("unpublished");
    expect(out.audioIsBlob).toBe(true);
  });

  test("SU-2 [R] 5b behavior: ownerId equals getCurrentUser().id", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload }) => ({
      ownerId: (await upload(makeResult())).ownerId,
      userId: (await clips.getCurrentUser()).id,
    }));
    expect(out.ownerId).toBe(out.userId);
    expect(out.ownerId).toBe("user-1");
  });

  test("SU-3 [C] 5b behavior: successive uploads get distinct, strictly increasing server ids", async ({ page }) => {
    const ids = await inBrowser(page, async ({ makeResult, upload }) => [
      (await upload(makeResult(), "a.wav")).id,
      (await upload(makeResult(), "b.wav")).id,
      (await upload(makeResult(), "c.wav")).id,
    ]);
    for (const id of ids) expect(id).toMatch(CLIP_ID);
    const n = ids.map((id) => Number(id.slice("clip-".length)));
    expect(n[1]).toBeGreaterThan(n[0]);
    expect(n[2]).toBeGreaterThan(n[1]);
  });

  test("SU-4 [R+C] 5b behavior: a second upload replaces the stored clip (matched by id, name and bytes)", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, makeFile, upload, snapshot, digest, num, b64 }) => {
      const first = await upload(makeResult(), "first.wav");
      const secondFile = makeFile(b64.wav3, "second.wav");
      const second = await upload(makeResult({ audio: secondFile, durationSeconds: 3 }), "second.wav");
      const stored = await snapshot();
      return {
        storedIsSecond: stored?.id === second.id,
        storedIsFirst: stored?.id === first.id,
        secondNewer: num(second.id) > num(first.id),
        storedFileName: stored?.fileName,
        storedDuration: stored?.durationSeconds,
        storedMime: stored?.mimeType,
        storedBytesAreSecond: stored?.sha === (await digest(secondFile)),
      };
    });
    expect(out).toEqual({
      storedIsSecond: true,
      storedIsFirst: false,
      secondNewer: true,
      storedFileName: "second.wav",
      storedDuration: 3,
      storedMime: "audio/wav",
      storedBytesAreSecond: true,
    });
  });

  test("SU-5 [C] 5b behavior: audio is a new Blob holding exactly the original bytes (AM-07)", async ({ page }) => {
    const out = await inBrowser(page, async ({ makeResult, makeFile, upload, digest }) => {
      const file = makeFile(undefined, "orig.wav");
      const clip = await upload(makeResult({ audio: file }), "orig.wav");
      return {
        sameRef: clip.audio === file,
        type: clip.audio.type,
        size: clip.audio.size,
        inputSize: file.size,
        bytesEqual: (await digest(clip.audio)) === (await digest(file)),
      };
    });
    expect(out.sameRef).toBe(false);
    expect(out.type).toBe("audio/wav");
    expect(out.size).toBe(out.inputSize);
    expect(out.bytesEqual).toBe(true);
  });

  test("SU-6 [C/I] 5b behavior: resolves a new object; input not mutated; metadata equals a later read, as a separate object", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, meta }) => {
      const input = makeResult();
      const inputAudio = input.audio;
      const before = JSON.stringify({ ...input, audio: undefined });
      const clip = await upload(input);
      const later = await clips.getUnpublishedClip();
      return {
        isInput: (clip as unknown) === input,
        inputUnchanged: JSON.stringify({ ...input, audio: undefined }) === before && input.audio === inputAudio,
        inputKeys: Object.keys(input).sort(),
        metaEqual: JSON.stringify(meta(clip)) === JSON.stringify(meta(later)),
        sameObjectAsLater: clip === later,
      };
    });
    expect(out).toEqual({
      isInput: false,
      inputUnchanged: true,
      inputKeys: ["audio", "durationSeconds", "mimeType", "status"],
      metaEqual: true,
      sameObjectAsLater: false,
    });
  });

  test("SU-7 [R+C] 5b behavior: later input mutation does not change the stored clip; audio is not shared", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, makeFile, upload, snapshot, digest, b64 }) => {
      const input = makeResult();
      const originalSha = await digest(input.audio);
      const clip = await upload(input);
      input.durationSeconds = 99;
      input.mimeType = "audio/mpeg";
      input.audio = makeFile(b64.wav3, "other.wav");
      const stored = await snapshot();
      return {
        returnedDuration: clip.durationSeconds,
        storedDuration: stored?.durationSeconds,
        storedMime: stored?.mimeType,
        storedBytesOriginal: stored?.sha === originalSha,
        audioShared: clip.audio === input.audio,
      };
    });
    expect(out).toEqual({
      returnedDuration: 5,
      storedDuration: 5,
      storedMime: "audio/wav",
      storedBytesOriginal: true,
      audioShared: false,
    });
  });
});

test.describe("characterization: setUnpublishedClip() empty data", () => {
  test("SU-8 [B] 5b behavior: empty fileName '' is rejected (422 VALIDATION_ERROR -> UploadFailedError); stored clip unchanged", async ({
    page,
  }) => {
    const statuses: number[] = [];
    page.on("response", (r) => {
      if (r.request().method() === "POST" && r.url().includes("/api/uploads")) statuses.push(r.status());
    });
    const out = await inBrowser(page, async ({ makeResult, upload, snapshot, errorName }) => {
      await upload(makeResult(), "seed.wav");
      const before = await snapshot();
      const error = await errorName(upload(makeResult(), ""));
      return { error, unchanged: JSON.stringify(await snapshot()) === JSON.stringify(before) };
    });
    expect(out).toEqual({ error: "UploadFailedError", unchanged: true });
    expect(statuses).toEqual([201, 422]);
  });

  test("SU-9 [B] 5b behavior: zero-byte File and zero-byte Blob (declared audio/wav) are rejected as empty (400); stored clip unchanged", async ({
    page,
  }) => {
    const statuses: number[] = [];
    page.on("response", (r) => {
      if (r.request().method() === "POST" && r.url().includes("/api/uploads")) statuses.push(r.status());
    });
    const out = await inBrowser(page, async ({ makeResult, upload, snapshot, errorName }) => {
      await upload(makeResult(), "seed.wav");
      const before = await snapshot();
      const emptyFile = new File([], "empty.wav", { type: "audio/wav" });
      const emptyBlob = new Blob([], { type: "audio/wav" });
      const fileError = await errorName(upload(makeResult({ audio: emptyFile }), "empty.wav"));
      const blobError = await errorName(upload(makeResult({ audio: emptyBlob }), "tone.wav"));
      return { fileError, blobError, unchanged: JSON.stringify(await snapshot()) === JSON.stringify(before) };
    });
    expect(out).toEqual({ fileError: "UploadFailedError", blobError: "UploadFailedError", unchanged: true });
    // The empty-body rule (VR-01 step 4), not a format rejection.
    expect(statuses).toEqual([201, 400, 400]);
  });
});

test.describe("characterization: setUnpublishedClip() invalid / malformed input (validated in 5b)", () => {
  test("SU-10 [C+B] 5b behavior: claimed durations are ignored (server measures 5 s); real 61 s and 60.04 s are rejected, 60.00 s accepted", async ({
    page,
  }) => {
    const longWavs = {
      wav60: makeWav(60).toString("base64"),
      wav6004: makeWav(60.04).toString("base64"),
      wav61: makeWav(61).toString("base64"),
    };
    const out = await inBrowser(
      page,
      async ({ makeResult, makeFile, upload, snapshot, errorName }, wavs) => {
        const claimed = [NaN, -1, 0, Infinity, 61, 60.04];
        const storedDurations: number[] = [];
        for (const d of claimed) {
          storedDurations.push((await upload(makeResult({ durationSeconds: d }), "claimed.wav")).durationSeconds);
        }
        const before = await snapshot();
        const e61 = await errorName(upload(makeResult({ audio: makeFile(wavs.wav61, "long.wav") }), "long.wav"));
        const after61 = JSON.stringify(await snapshot()) === JSON.stringify(before);
        const e6004 = await errorName(upload(makeResult({ audio: makeFile(wavs.wav6004, "edge.wav") }), "edge.wav"));
        const after6004 = JSON.stringify(await snapshot()) === JSON.stringify(before);
        const ok60 = await upload(makeResult({ audio: makeFile(wavs.wav60, "sixty.wav") }), "sixty.wav");
        return { storedDurations, e61, after61, e6004, after6004, ok60: ok60.durationSeconds };
      },
      longWavs,
    );
    expect(out.storedDurations).toEqual([5, 5, 5, 5, 5, 5]);
    expect(out).toMatchObject({
      e61: "DurationLimitError",
      after61: true,
      e6004: "DurationLimitError",
      after6004: true,
    });
    expect(out.ok60).toBeCloseTo(60, 6);
  });

  test("SU-11 [C+B] 5b behavior: claimed MIME types are ignored (stored audio/wav); unsupported declared formats are rejected", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, makeFile, upload, snapshot, errorName, b64 }) => {
      const stored: string[] = [];
      for (const m of ["video/mp4", "audio/webm", ""]) {
        stored.push((await upload(makeResult({ mimeType: m }), "claimed.wav")).mimeType);
      }
      const before = await snapshot();
      const mp4 = await errorName(
        upload(makeResult({ audio: makeFile(b64.wav5, "clip.mp4", "audio/mp4") }), "clip.mp4"),
      );
      const conflicting = await errorName(
        upload(makeResult({ audio: makeFile(b64.wav5, "tone.wav", "audio/mpeg") }), "tone.wav"),
      );
      return { stored, mp4, conflicting, unchanged: JSON.stringify(await snapshot()) === JSON.stringify(before) };
    });
    expect(out).toEqual({
      stored: ["audio/wav", "audio/wav", "audio/wav"],
      mp4: "UnsupportedFormatError",
      conflicting: "UnsupportedFormatError",
      unchanged: true,
    });
  });

  test("SU-12 [B] 5b behavior: a missing or 'published' status is never stored; clips are always unpublished", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, upload, snapshot }) => {
      const noStatus = makeResult();
      delete noStatus.status;
      const a = await upload(noStatus, "a.wav");
      const b = await upload(makeResult({ status: "published" }), "b.wav");
      return { a: a.status, b: b.status, stored: (await snapshot())?.status };
    });
    expect(out).toEqual({ a: "unpublished", b: "unpublished", stored: "unpublished" });
  });

  test("SU-13 [R] 5b behavior: the fileName argument is stored even when it differs from audio.name; path components are stripped", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, upload }) => ({
      renamed: (await upload(makeResult(), "renamed.wav")).fileName,
      withPath: (await upload(makeResult(), "sub/dir/clip.wav")).fileName,
    }));
    expect(out).toEqual({ renamed: "renamed.wav", withPath: "clip.wav" });
  });

  test("SU-14 [R] 5b behavior: id/ownerId/fileName supplied inside result are ignored; the server assigns them", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, upload }) => {
      const clip = await upload(
        makeResult({ id: "clip-999999", ownerId: "user-2", fileName: "inner.wav" }),
        "outer.wav",
      );
      return { id: clip.id, ownerId: clip.ownerId, fileName: clip.fileName };
    });
    expect(out.id).toMatch(CLIP_ID);
    expect(out.id).not.toBe("clip-999999");
    expect(out.ownerId).toBe("user-1");
    expect(out.fileName).toBe("outer.wav");
  });

  test("SU-15 [B] 5b behavior: unknown extra properties on result are not copied into the clip", async ({ page }) => {
    const keys = await inBrowser(page, async ({ makeResult, upload }) =>
      Object.keys(await upload(makeResult({ extra: "x", nested: { a: 1 } }))).sort(),
    );
    expect(keys).toEqual(SEVEN_KEYS);
  });

  test("SU-16 [B] 5b behavior: non-string fileName (42, null, undefined, omitted) is rejected before any request; stored clip unchanged", async ({
    page,
  }) => {
    await inBrowser(page, async ({ makeResult, upload }) => {
      await upload(makeResult(), "seed.wav");
    });
    const before = await inBrowser(page, async ({ snapshot }) => snapshot());
    let out: string[] = [];
    const requests = await countApiRequests(page, async () => {
      out = await inBrowser(page, async ({ clips, makeResult, errorName }) => {
        const opts = { ownershipConfirmed: true };
        return [
          await errorName(clips.setUnpublishedClip(makeResult(), 42, opts)),
          await errorName(clips.setUnpublishedClip(makeResult(), null, opts)),
          await errorName(clips.setUnpublishedClip(makeResult(), undefined, opts)),
          await errorName(clips.setUnpublishedClip(makeResult())),
        ];
      });
    });
    expect(out).toEqual(["UploadFailedError", "UploadFailedError", "UploadFailedError", "UploadFailedError"]);
    expect(requests).toBe(0);
    expect(await inBrowser(page, async ({ snapshot }) => snapshot())).toEqual(before);
  });

  test("SU-17 [B] 5b behavior: null, undefined or missing result is rejected before any request; no clip without audio is stored", async ({
    page,
  }) => {
    await inBrowser(page, async ({ makeResult, upload }) => {
      await upload(makeResult(), "seed.wav");
    });
    const before = await inBrowser(page, async ({ snapshot }) => snapshot());
    let out: string[] = [];
    const requests = await countApiRequests(page, async () => {
      out = await inBrowser(page, async ({ clips, errorName }) => {
        const opts = { ownershipConfirmed: true };
        return [
          await errorName(clips.setUnpublishedClip(null, "tone.wav", opts)),
          await errorName(clips.setUnpublishedClip(undefined, "tone.wav", opts)),
          await errorName(clips.setUnpublishedClip()),
        ];
      });
    });
    expect(out).toEqual(["UploadFailedError", "UploadFailedError", "UploadFailedError"]);
    expect(requests).toBe(0);
    expect(await inBrowser(page, async ({ snapshot }) => snapshot())).toEqual(before);
  });

  test("SU-18 [B] 5b behavior: string or number result is rejected before any request; no indexed keys are stored", async ({
    page,
  }) => {
    await inBrowser(page, async ({ makeResult, upload }) => {
      await upload(makeResult(), "seed.wav");
    });
    const before = await inBrowser(page, async ({ snapshot }) => snapshot());
    let out: string[] = [];
    const requests = await countApiRequests(page, async () => {
      out = await inBrowser(page, async ({ clips, errorName }) => {
        const opts = { ownershipConfirmed: true };
        return [
          await errorName(clips.setUnpublishedClip("ab", "tone.wav", opts)),
          await errorName(clips.setUnpublishedClip(42, "tone.wav", opts)),
        ];
      });
    });
    expect(out).toEqual(["UploadFailedError", "UploadFailedError"]);
    expect(requests).toBe(0);
    expect(await inBrowser(page, async ({ snapshot }) => snapshot())).toEqual(before);
  });

  test("SU-19 [I] 5b behavior: malformed calls store nothing; the next valid upload still gets a greater id", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, makeFile, upload, snapshot, errorName, num }) => {
      const first = await upload(makeResult(), "first.wav");
      const corrupt = new File([new TextEncoder().encode("NOT_AUDIO_CORRUPT_DATA_".repeat(64))], "bad.wav", {
        type: "audio/wav",
      });
      const errors = [
        await errorName(clips.setUnpublishedClip(null, "x.wav", { ownershipConfirmed: true })),
        await errorName(upload(makeResult(), "")),
        await errorName(upload(makeResult({ audio: corrupt }), "bad.wav")),
      ];
      const between = await snapshot();
      const second = await upload(makeResult({ audio: makeFile() }), "second.wav");
      return {
        errors,
        firstKept: between?.id === first.id && between?.fileName === "first.wav",
        secondGreater: num(second.id) > num(first.id),
      };
    });
    expect(out).toEqual({
      errors: ["UploadFailedError", "UploadFailedError", "InvalidAudioError"],
      firstKept: true,
      secondGreater: true,
    });
  });
});

// ---------------------------------------------------------------------------
// getUnpublishedClip() — backend E4 + E8
// ---------------------------------------------------------------------------
test.describe("characterization: getUnpublishedClip()", () => {
  test("GG-1 [R] 5b behavior: resolves null for an empty store", async ({ page }) => {
    expect(await inBrowser(page, async ({ clips }) => clips.getUnpublishedClip())).toBeNull();
  });

  test("GG-2 [C] 5b behavior: resolves the stored clip (equal metadata, identical bytes) as a new object", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, meta, digest }) => {
      const input = makeResult();
      const stored = await upload(input);
      const got = await clips.getUnpublishedClip();
      return {
        metaEqual: JSON.stringify(meta(got)) === JSON.stringify(meta(stored)),
        bytesEqual: (await digest(got.audio)) === (await digest(input.audio)),
        sameObject: got === stored,
      };
    });
    expect(out).toEqual({ metaEqual: true, bytesEqual: true, sameObject: false });
  });

  test("GG-3 [R] 5b behavior: resolves the replacement clip after another upload", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, makeFile, upload, digest, b64 }) => {
      await upload(makeResult(), "first.wav");
      const file = makeFile(b64.wav3, "second.wav");
      const second = await upload(makeResult({ audio: file }), "second.wav");
      const got = await clips.getUnpublishedClip();
      return {
        isSecond: got.id === second.id,
        fileName: got.fileName,
        bytesAreSecond: (await digest(got.audio)) === (await digest(file)),
      };
    });
    expect(out).toEqual({ isSecond: true, fileName: "second.wav", bytesAreSecond: true });
  });

  test("GG-4 [C] 5b behavior: repeated calls resolve equal but distinct objects", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, meta, digest }) => {
      await upload(makeResult());
      const a = await clips.getUnpublishedClip();
      const b = await clips.getUnpublishedClip();
      return {
        metaEqual: JSON.stringify(meta(a)) === JSON.stringify(meta(b)),
        bytesEqual: (await digest(a.audio)) === (await digest(b.audio)),
        sameObject: a === b,
        sameAudio: a.audio === b.audio,
      };
    });
    expect(out).toEqual({ metaEqual: true, bytesEqual: true, sameObject: false, sameAudio: false });
  });

  test("GG-5 [B] 5b behavior: mutating a resolved clip (ownerId, status, fileName, duration) does not change the stored clip", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, snapshot }) => {
      await upload(makeResult(), "tone.wav");
      const before = await snapshot();
      const got = await clips.getUnpublishedClip();
      got.ownerId = "user-2";
      got.status = "published";
      got.fileName = "hacked.wav";
      got.durationSeconds = 1;
      const after = await snapshot();
      return { unchanged: JSON.stringify(after) === JSON.stringify(before), after };
    });
    expect(out.unchanged).toBe(true);
    expect(out.after).toMatchObject({ ownerId: "user-1", status: "unpublished", fileName: "tone.wav", durationSeconds: 5 });
  });

  test("GG-6 [R] 5b behavior: extra runtime arguments are ignored", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, meta }) => {
      await upload(makeResult());
      const plain = await clips.getUnpublishedClip();
      const withArgs = await clips.getUnpublishedClip("x", 1, { id: "clip-999" });
      return JSON.stringify(meta(plain)) === JSON.stringify(meta(withArgs));
    });
    expect(out).toBe(true);
  });

  test("GG-7 [R] 5b behavior: resolves null again after removal", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload }) => {
      await upload(makeResult());
      await clips.removeUnpublishedClip();
      return clips.getUnpublishedClip();
    });
    expect(out).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// removeUnpublishedClip() — backend E5 (idempotent)
// ---------------------------------------------------------------------------
test.describe("characterization: removeUnpublishedClip()", () => {
  test("RM-1 [R] 5b behavior: removes an existing clip and resolves undefined", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload }) => {
      await upload(makeResult());
      const result = await clips.removeUnpublishedClip();
      return { resultIsUndefined: result === undefined, after: await clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ resultIsUndefined: true, after: null });
  });

  test("RM-2 [R] 5b behavior: removing from an empty store resolves and leaves null", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, errorName }) => ({
      outcome: await errorName(clips.removeUnpublishedClip()),
      after: await clips.getUnpublishedClip(),
    }));
    expect(out).toEqual({ outcome: "resolved", after: null });
  });

  test("RM-3 [R] 5b behavior: repeated removal resolves and stays null", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, errorName }) => {
      await upload(makeResult());
      const outcomes = [
        await errorName(clips.removeUnpublishedClip()),
        await errorName(clips.removeUnpublishedClip()),
        await errorName(clips.removeUnpublishedClip()),
      ];
      return { outcomes, after: await clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ outcomes: ["resolved", "resolved", "resolved"], after: null });
  });

  test("RM-4 [R+C] 5b behavior: the id sequence is not reset by removal (upload, remove, upload gives a greater id)", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, num }) => {
      const a = await upload(makeResult(), "a.wav");
      await clips.removeUnpublishedClip();
      const b = await upload(makeResult(), "b.wav");
      return { a: a.id, b: b.id, greater: num(b.id) > num(a.id) };
    });
    expect(out.a).toMatch(CLIP_ID);
    expect(out.b).toMatch(CLIP_ID);
    expect(out.greater).toBe(true);
  });

  test("RM-5 [R] 5b behavior: a previously held clip keeps its data and readable audio after removal", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, meta, digest }) => {
      const held = await upload(makeResult(), "held.wav");
      const metaBefore = JSON.stringify(meta(held));
      const shaBefore = await digest(held.audio);
      await clips.removeUnpublishedClip();
      return {
        metaKept: JSON.stringify(meta(held)) === metaBefore,
        audioReadable: (await digest(held.audio)) === shaBefore,
        storeEmpty: (await clips.getUnpublishedClip()) === null,
      };
    });
    expect(out).toEqual({ metaKept: true, audioReadable: true, storeEmpty: true });
  });

  test("RM-6 [R] 5b behavior: extra runtime arguments are ignored (store is still cleared)", async ({ page }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload }) => {
      await upload(makeResult());
      await clips.removeUnpublishedClip("x", 1, { id: "clip-1" });
      return clips.getUnpublishedClip();
    });
    expect(out).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Page lifetime — persistence (AM-01, INV-15)
// ---------------------------------------------------------------------------
test.describe("characterization: page lifetime", () => {
  test("PL-1 [C] 5b behavior: a page reload keeps the stored clip (same id, name, duration, bytes); ids keep increasing", async ({
    page,
  }) => {
    const before = await inBrowser(page, async ({ makeResult, upload, snapshot }) => {
      await upload(makeResult(), "persist.wav");
      return snapshot();
    });
    await page.reload();
    await installHelpers(page);
    const after = await inBrowser(page, async ({ makeResult, upload, snapshot, num }) => {
      const kept = await snapshot();
      const next = await upload(makeResult(), "next.wav");
      return { kept, nextNumber: num(next.id) };
    });
    expect(before).not.toBeNull();
    expect(after.kept).toEqual(before);
    expect(after.nextNumber).toBeGreaterThan(Number(before!.id.slice("clip-".length)));
  });
});

// ---------------------------------------------------------------------------
// New in 5b: ownership, invalid audio, recordings (CR-1 … CR-6)
// ---------------------------------------------------------------------------
test.describe("characterization: 5b additions", () => {
  test("CR-1 5b behavior: ownershipConfirmed false is rejected (OwnershipNotConfirmedError); stored clip unchanged", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, upload, snapshot, errorName }) => {
      await upload(makeResult(), "seed.wav");
      const before = await snapshot();
      const error = await errorName(
        clips.setUnpublishedClip(makeResult(), "tone.wav", { ownershipConfirmed: false }),
      );
      return { error, unchanged: JSON.stringify(await snapshot()) === JSON.stringify(before) };
    });
    expect(out).toEqual({ error: "OwnershipNotConfirmedError", unchanged: true });
  });

  test("CR-2 5b behavior: undecodable bytes named .wav are rejected (InvalidAudioError); stored clip unchanged", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ makeResult, upload, snapshot, errorName }) => {
      await upload(makeResult(), "seed.wav");
      const before = await snapshot();
      const corrupt = new File([new TextEncoder().encode("NOT_AUDIO_CORRUPT_DATA_".repeat(64))], "corrupt.wav", {
        type: "audio/wav",
      });
      const error = await errorName(upload(makeResult({ audio: corrupt }), "corrupt.wav"));
      return { error, unchanged: JSON.stringify(await snapshot()) === JSON.stringify(before) };
    });
    expect(out).toEqual({ error: "InvalidAudioError", unchanged: true });
  });

  test("CR-3 5b behavior: saveRecordingClip stores the bytes with a content-derived MIME and server duration", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeFile, digest }) => {
      const audio = new Blob([await makeFile().arrayBuffer()], { type: "audio/wav" });
      const saved = await clips.saveRecordingClip({ audio, durationSeconds: 99, mimeType: "audio/wav" });
      const current = await clips.getCurrentRecordingClip();
      return {
        id: saved.id,
        ownerId: saved.ownerId,
        status: saved.status,
        mimeType: saved.mimeType,
        durationSeconds: saved.durationSeconds,
        currentIsSaved: current?.id === saved.id,
        bytesEqual: current ? (await digest(current.audio)) === (await digest(audio)) : false,
      };
    });
    expect(out.id).toMatch(CLIP_ID);
    expect(out).toMatchObject({
      ownerId: "user-1",
      status: "unpublished",
      mimeType: "audio/wav",
      currentIsSaved: true,
      bytesEqual: true,
    });
    expect(out.durationSeconds).toBeCloseTo(5, 6);
  });

  test("CR-4 5b behavior: a recording and an upload coexist; removing the upload keeps the recording", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, makeFile, upload }) => {
      const up = await upload(makeResult(), "up.wav");
      const rec = await clips.saveRecordingClip({
        audio: new Blob([await makeFile().arrayBuffer()], { type: "audio/wav" }),
        durationSeconds: 5,
        mimeType: "audio/wav",
      });
      const bothUpload = (await clips.getUnpublishedClip())?.id;
      const bothRecording = (await clips.getCurrentRecordingClip())?.id;
      await clips.removeUnpublishedClip();
      return {
        uploadKept: bothUpload === up.id,
        recordingKept: bothRecording === rec.id,
        afterRemoveUpload: await clips.getUnpublishedClip(),
        afterRemoveRecording: (await clips.getCurrentRecordingClip())?.id === rec.id,
      };
    });
    expect(out).toEqual({
      uploadKept: true,
      recordingKept: true,
      afterRemoveUpload: null,
      afterRemoveRecording: true,
    });
  });

  test("CR-5 5b behavior: queued recording saves are serialized; a superseded save is never sent; the latest is stored", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeFile, digest, errorName, num, b64 }) => {
      const blob = async (data: string) => new Blob([await makeFile(data).arrayBuffer()], { type: "audio/wav" });
      const a = await blob(b64.wav3);
      const b = await blob(b64.wav5);
      const c = await blob(b64.wav3);
      const p1 = clips.saveRecordingClip({ audio: a, durationSeconds: 3, mimeType: "audio/wav" });
      const p2 = clips.saveRecordingClip({ audio: b, durationSeconds: 5, mimeType: "audio/wav" });
      const p3 = clips.saveRecordingClip({ audio: c, durationSeconds: 3, mimeType: "audio/wav" });
      const superseded = await errorName(p2);
      const [s1, s3] = await Promise.all([p1, p3]);
      const current = await clips.getCurrentRecordingClip();
      return {
        superseded,
        thirdNewer: num(s3.id) > num(s1.id),
        currentIsThird: current?.id === s3.id && (await digest(current.audio)) === (await digest(c)),
      };
    });
    expect(out).toEqual({ superseded: "RecordingSupersededError", thirdNewer: true, currentIsThird: true });
  });

  test("CR-6 5b behavior: a saved recording survives a page reload with identical bytes", async ({ page }) => {
    const before = await inBrowser(page, async ({ clips, makeFile, digest }) => {
      const audio = new Blob([await makeFile().arrayBuffer()], { type: "audio/wav" });
      const saved = await clips.saveRecordingClip({ audio, durationSeconds: 5, mimeType: "audio/wav" });
      return { id: saved.id, sha: await digest(audio) };
    });
    await page.reload();
    await installHelpers(page);
    const after = await inBrowser(page, async ({ clips, digest }) => {
      const current = await clips.getCurrentRecordingClip();
      return current ? { id: current.id, sha: await digest(current.audio) } : null;
    });
    expect(after).toEqual(before);
  });
});
