/**
 * Final Milestone Deliverable 5a: characterization tests for the legacy
 * temporary clip store `frontend/src/data/clips.ts` (S-7 / AC-07; S-1 / AC-01
 * has no data module in Milestone 2).
 *
 * These tests record what the existing code ACTUALLY does (as of tag
 * `m2-submit`), whether that behavior is correct or not. They are not a
 * specification of desired behavior. Findings are documented in FINAL.md §5
 * (CH-01 … CH-11) and are intentionally NOT fixed here.
 *
 * Execution: Chromium, against Vite's module server, the same way as
 * `frontend/tests/unit/upload.unit.spec.ts`. Run with:
 *   cd frontend && npx playwright test -c playwright.characterization.config.ts
 *
 * Import resolution: `test`/`expect` come from the existing fixture
 * `frontend/tests/coverage-test.ts`. Node resolves that fixture's
 * `@playwright/test` import from `frontend/node_modules`, the instance the
 * runner uses. The `import type` lines are erased at transpile time, so no app
 * code loads in Node.
 *
 * Isolation: every test gets a fresh browser context and navigates to "/", so
 * the clip module is evaluated again. Each test starts with an empty store and
 * the id counter at 1, and no test depends on another test's order.
 */
import { expect, test, type Page } from "../../frontend/tests/coverage-test";
import type { UploadResult } from "../../frontend/src/audio/upload";
import type { CurrentUser, UnpublishedClip } from "../../frontend/src/data/clips";

const CLIPS_MODULE = "/src/data/clips.ts";

/** Shape of the clip module as loaded in the browser (runtime calls may pass malformed args). */
interface ClipsModule {
  getCurrentUser: (...args: unknown[]) => CurrentUser;
  setUnpublishedClip: (...args: unknown[]) => UnpublishedClip;
  getUnpublishedClip: (...args: unknown[]) => UnpublishedClip | null;
  removeUnpublishedClip: (...args: unknown[]) => void;
}

/** Helpers installed on `window.__char` before each test. */
interface CharHelpers {
  clips: ClipsModule;
  /** A small in-memory File (the store never decodes audio). */
  makeFile: (name?: string, type?: string, bytes?: number[]) => File;
  /** A well-formed UploadResult, matching `frontend/src/audio/upload.ts`. */
  makeResult: (overrides?: Partial<UploadResult>) => UploadResult;
}

type CharWindow = Window & { __char: CharHelpers };

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await page.evaluate(async (modPath) => {
    const clips = await import(modPath);
    const makeFile = (name = "tone.wav", type = "audio/wav", bytes: number[] = [82, 73, 70, 70, 1, 2, 3, 4]) =>
      new File([new Uint8Array(bytes)], name, { type });
    const makeResult = (overrides: Record<string, unknown> = {}) => ({
      audio: makeFile(),
      durationSeconds: 5,
      mimeType: "audio/wav",
      status: "unpublished",
      ...overrides,
    });
    (window as unknown as CharWindow).__char = { clips, makeFile, makeResult } as unknown as CharHelpers;
  }, CLIPS_MODULE);
});

/** Runs `fn` in the browser with the helpers. `fn` must be self-contained. */
function inBrowser<R>(page: Page, fn: (h: CharHelpers) => R | Promise<R>): Promise<R> {
  return page.evaluate(`(${fn.toString()})(window.__char)`) as Promise<R>;
}

// ---------------------------------------------------------------------------
// getCurrentUser(): takes no parameters. TypeScript rejects arguments at
// compile time, so "invalid arguments" do not apply at the type level. At
// runtime JavaScript ignores extra arguments (characterized in GU-4). Store
// states (empty / populated / removed) are characterized instead.
// ---------------------------------------------------------------------------
test.describe("characterization: getCurrentUser()", () => {
  test("GU-1 current behavior: returns exactly the mock user { id: 'user-1', displayName: 'Demo User' }", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips }) => {
      const user = clips.getCurrentUser();
      return { user, keys: Object.keys(user).sort() };
    });
    expect(out.user).toEqual({ id: "user-1", displayName: "Demo User" });
    expect(out.keys).toEqual(["displayName", "id"]);
  });

  test("GU-2 current behavior: repeated calls return equal but distinct objects", async ({ page }) => {
    const out = await inBrowser(page, ({ clips }) => {
      const a = clips.getCurrentUser();
      const b = clips.getCurrentUser();
      return { a, b, same: a === b };
    });
    expect(out.a).toEqual(out.b);
    expect(out.same).toBe(false);
  });

  test("GU-3 current behavior: returned copy is mutable and mutating it does not affect later calls", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips }) => {
      const first = clips.getCurrentUser() as unknown as Record<string, unknown>;
      const frozen = Object.isFrozen(first);
      first.id = "user-2";
      first.displayName = "Hacked";
      first.extra = true;
      return { frozen, mutated: { ...first }, next: clips.getCurrentUser() };
    });
    expect(out.frozen).toBe(false);
    expect(out.mutated).toEqual({ id: "user-2", displayName: "Hacked", extra: true });
    expect(out.next).toEqual({ id: "user-1", displayName: "Demo User" });
  });

  test("GU-4 current behavior: extra runtime arguments are ignored", async ({ page }) => {
    const out = await inBrowser(page, ({ clips }) => clips.getCurrentUser("user-2", null, { id: "x" }));
    expect(out).toEqual({ id: "user-1", displayName: "Demo User" });
  });

  test("GU-5 current behavior: result is independent of empty, populated, and removed store states", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const empty = clips.getCurrentUser();
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      const populated = clips.getCurrentUser();
      clips.removeUnpublishedClip();
      const removed = clips.getCurrentUser();
      return { empty, populated, removed };
    });
    const expected = { id: "user-1", displayName: "Demo User" };
    expect(out.empty).toEqual(expected);
    expect(out.populated).toEqual(expected);
    expect(out.removed).toEqual(expected);
  });
});

// ---------------------------------------------------------------------------
// setUnpublishedClip(result, fileName)
// ---------------------------------------------------------------------------
test.describe("characterization: setUnpublishedClip() normal input", () => {
  test("SU-1 current behavior: valid upload returns result + id 'clip-1', ownerId 'user-1', fileName", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const clip = clips.setUnpublishedClip(makeResult(), "tone.wav");
      return {
        keys: Object.keys(clip).sort(),
        id: clip.id,
        ownerId: clip.ownerId,
        fileName: clip.fileName,
        durationSeconds: clip.durationSeconds,
        mimeType: clip.mimeType,
        status: clip.status,
        audioIsFile: clip.audio instanceof File,
      };
    });
    expect(out).toEqual({
      keys: ["audio", "durationSeconds", "fileName", "id", "mimeType", "ownerId", "status"],
      id: "clip-1",
      ownerId: "user-1",
      fileName: "tone.wav",
      durationSeconds: 5,
      mimeType: "audio/wav",
      status: "unpublished",
      audioIsFile: true,
    });
  });

  test("SU-2 current behavior: ownerId equals getCurrentUser().id", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => ({
      ownerId: clips.setUnpublishedClip(makeResult(), "tone.wav").ownerId,
      userId: clips.getCurrentUser().id,
    }));
    expect(out.ownerId).toBe(out.userId);
    expect(out.ownerId).toBe("user-1");
  });

  test("SU-3 current behavior: successive calls generate distinct sequential ids", async ({ page }) => {
    const ids = await inBrowser(page, ({ clips, makeResult }) => [
      clips.setUnpublishedClip(makeResult(), "a.wav").id,
      clips.setUnpublishedClip(makeResult(), "b.wav").id,
      clips.setUnpublishedClip(makeResult(), "c.wav").id,
    ]);
    expect(ids).toEqual(["clip-1", "clip-2", "clip-3"]);
  });

  test("SU-4 current behavior: a second call replaces the previously stored clip", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult, makeFile }) => {
      const first = clips.setUnpublishedClip(makeResult(), "first.wav");
      const second = clips.setUnpublishedClip(
        makeResult({ audio: makeFile("second.mp3", "audio/mpeg"), mimeType: "audio/mpeg", durationSeconds: 12 }),
        "second.mp3",
      );
      const stored = clips.getUnpublishedClip();
      return {
        storedIsSecond: stored === second,
        storedIsFirst: stored === first,
        storedId: stored?.id,
        storedFileName: stored?.fileName,
        storedMime: stored?.mimeType,
      };
    });
    expect(out).toEqual({
      storedIsSecond: true,
      storedIsFirst: false,
      storedId: "clip-2",
      storedFileName: "second.mp3",
      storedMime: "audio/mpeg",
    });
  });

  test("SU-5 current behavior: original audio File is preserved by reference with unchanged bytes", async ({
    page,
  }) => {
    const out = await inBrowser(page, async ({ clips, makeResult, makeFile }) => {
      const bytes = [82, 73, 70, 70, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0];
      const file = makeFile("orig.wav", "audio/wav", bytes);
      const clip = clips.setUnpublishedClip(makeResult({ audio: file }), "orig.wav");
      const stored = new Uint8Array(await clip.audio.arrayBuffer());
      return {
        sameRef: clip.audio === file,
        name: (clip.audio as File).name,
        type: clip.audio.type,
        size: clip.audio.size,
        bytesEqual: stored.length === bytes.length && stored.every((b, i) => b === bytes[i]),
      };
    });
    expect(out).toEqual({ sameRef: true, name: "orig.wav", type: "audio/wav", size: 14, bytesEqual: true });
  });

  test("SU-6 current behavior: returns the stored object itself, a new object distinct from the input; input not mutated", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const result = makeResult();
      const clip = clips.setUnpublishedClip(result, "tone.wav");
      return {
        returnedIsStored: clip === clips.getUnpublishedClip(),
        returnedIsInput: (clip as unknown) === result,
        inputKeys: Object.keys(result).sort(),
      };
    });
    expect(out).toEqual({
      returnedIsStored: true,
      returnedIsInput: false,
      inputKeys: ["audio", "durationSeconds", "mimeType", "status"],
    });
  });

  test("SU-7 current behavior: shallow copy; later input mutation does not change the clip but audio is shared", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const result = makeResult() as unknown as Record<string, unknown>;
      const clip = clips.setUnpublishedClip(result, "tone.wav");
      result.durationSeconds = 999;
      result.mimeType = "audio/mpeg";
      return {
        storedDuration: clips.getUnpublishedClip()?.durationSeconds,
        storedMime: clips.getUnpublishedClip()?.mimeType,
        audioShared: clip.audio === result.audio,
      };
    });
    expect(out).toEqual({ storedDuration: 5, storedMime: "audio/wav", audioShared: true });
  });
});

test.describe("characterization: setUnpublishedClip() empty data", () => {
  test("SU-8 current behavior: empty fileName '' is stored as-is", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const clip = clips.setUnpublishedClip(makeResult(), "");
      return { returned: clip.fileName, stored: clips.getUnpublishedClip()?.fileName, id: clip.id };
    });
    expect(out).toEqual({ returned: "", stored: "", id: "clip-1" });
  });

  test("SU-9 current behavior: zero-byte File and zero-byte plain Blob are stored without error", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult, makeFile }) => {
      const emptyFile = makeFile("empty.wav", "audio/wav", []);
      const a = clips.setUnpublishedClip(makeResult({ audio: emptyFile }), "empty.wav");
      const aOut = { id: a.id, size: a.audio.size, sameRef: a.audio === emptyFile };
      const emptyBlob = new Blob([]);
      const b = clips.setUnpublishedClip(makeResult({ audio: emptyBlob }), "blob.wav");
      return {
        a: aOut,
        b: { id: b.id, size: b.audio.size, isFile: b.audio instanceof File, sameRef: b.audio === emptyBlob },
        storedIsB: clips.getUnpublishedClip() === b,
      };
    });
    expect(out).toEqual({
      a: { id: "clip-1", size: 0, sameRef: true },
      b: { id: "clip-2", size: 0, isFile: false, sameRef: true },
      storedIsB: true,
    });
  });
});

test.describe("characterization: setUnpublishedClip() invalid / malformed input (no validation exists)", () => {
  test("SU-10 current behavior: invalid durations NaN, -1, 0, Infinity, 61, 60.04 are accepted verbatim", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) =>
      [Number.NaN, -1, 0, Number.POSITIVE_INFINITY, 61, 60.04].map((d) => {
        let threw = false;
        let stored: number | undefined;
        try {
          clips.setUnpublishedClip(makeResult({ durationSeconds: d }), "tone.wav");
          stored = clips.getUnpublishedClip()?.durationSeconds;
        } catch {
          threw = true;
        }
        return { threw, isNaN: Number.isNaN(stored), stored: Number.isNaN(stored) ? "NaN" : String(stored) };
      }),
    );
    expect(out).toEqual([
      { threw: false, isNaN: true, stored: "NaN" },
      { threw: false, isNaN: false, stored: "-1" },
      { threw: false, isNaN: false, stored: "0" },
      { threw: false, isNaN: false, stored: "Infinity" },
      { threw: false, isNaN: false, stored: "61" },
      { threw: false, isNaN: false, stored: "60.04" },
    ]);
  });

  test("SU-11 current behavior: unsupported MIME types 'video/mp4', 'audio/webm', '' are accepted", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) =>
      ["video/mp4", "audio/webm", ""].map((m) => {
        const clip = clips.setUnpublishedClip(
          makeResult({ mimeType: m as UploadResult["mimeType"] }),
          "x.bin",
        );
        return clips.getUnpublishedClip() === clip ? clip.mimeType : "not stored";
      }),
    );
    expect(out).toEqual(["video/mp4", "audio/webm", ""]);
  });

  test("SU-12 current behavior: missing status leaves no status key; status 'published' is stored", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const noStatus = makeResult() as unknown as Record<string, unknown>;
      delete noStatus.status;
      const a = clips.setUnpublishedClip(noStatus, "a.wav");
      const aHasStatus = "status" in a;
      const b = clips.setUnpublishedClip(makeResult({ status: "published" as "unpublished" }), "b.wav");
      return { aHasStatus, aStatus: a.status ?? "undefined", bStatus: b.status, storedStatus: clips.getUnpublishedClip()?.status };
    });
    expect(out).toEqual({ aHasStatus: false, aStatus: "undefined", bStatus: "published", storedStatus: "published" });
  });

  test("SU-13 current behavior: fileName inconsistent with audio.name is stored as given", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult, makeFile }) => {
      const clip = clips.setUnpublishedClip(makeResult({ audio: makeFile("real.wav") }), "other.mp3");
      return { fileName: clip.fileName, audioName: (clip.audio as File).name };
    });
    expect(out).toEqual({ fileName: "other.mp3", audioName: "real.wav" });
  });

  test("SU-14 current behavior: id/ownerId/fileName supplied inside result are overwritten by the store", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const result = { ...makeResult(), id: "evil-id", ownerId: "user-2", fileName: "spoof.wav" };
      const clip = clips.setUnpublishedClip(result, "real.wav");
      return { id: clip.id, ownerId: clip.ownerId, fileName: clip.fileName };
    });
    expect(out).toEqual({ id: "clip-1", ownerId: "user-1", fileName: "real.wav" });
  });

  test("SU-15 current behavior: unknown extra properties on result are copied into the clip", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const clip = clips.setUnpublishedClip({ ...makeResult(), caption: "hi", tags: ["a"] }, "tone.wav") as unknown as Record<
        string,
        unknown
      >;
      return { caption: clip.caption, tags: clip.tags };
    });
    expect(out).toEqual({ caption: "hi", tags: ["a"] });
  });

  test("SU-16 current behavior: non-string fileName (42, null, undefined, omitted) is stored as given", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const describe = (v: unknown) => (v === undefined ? "undefined" : v === null ? "null" : `${typeof v}:${String(v)}`);
      const n = clips.setUnpublishedClip(makeResult(), 42);
      const nl = clips.setUnpublishedClip(makeResult(), null);
      const u = clips.setUnpublishedClip(makeResult(), undefined);
      const omitted = clips.setUnpublishedClip(makeResult());
      return {
        number: describe(n.fileName),
        null: describe(nl.fileName),
        undefined: describe(u.fileName),
        omitted: describe(omitted.fileName),
        omittedHasKey: "fileName" in omitted,
        ids: [n.id, nl.id, u.id, omitted.id],
      };
    });
    expect(out).toEqual({
      number: "number:42",
      null: "null",
      undefined: "undefined",
      omitted: "undefined",
      omittedHasKey: true,
      ids: ["clip-1", "clip-2", "clip-3", "clip-4"],
    });
  });

  test("SU-17 current behavior: null or undefined result does not throw and stores a clip with no audio", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips }) => {
      const a = clips.setUnpublishedClip(null, "null.wav");
      const aKeys = Object.keys(a).sort();
      const b = clips.setUnpublishedClip(undefined, "undef.wav");
      const noArgs = clips.setUnpublishedClip();
      return {
        aKeys,
        a: { id: a.id, ownerId: a.ownerId, fileName: a.fileName, hasAudio: "audio" in a },
        bKeys: Object.keys(b).sort(),
        noArgsKeys: Object.keys(noArgs).sort(),
        noArgsId: noArgs.id,
        storedIsNoArgs: clips.getUnpublishedClip() === noArgs,
      };
    });
    expect(out).toEqual({
      aKeys: ["fileName", "id", "ownerId"],
      a: { id: "clip-1", ownerId: "user-1", fileName: "null.wav", hasAudio: false },
      bKeys: ["fileName", "id", "ownerId"],
      noArgsKeys: ["fileName", "id", "ownerId"],
      noArgsId: "clip-3",
      storedIsNoArgs: true,
    });
  });

  test("SU-18 current behavior: string result spreads indexed characters; number result adds no keys", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips }) => {
      const s = clips.setUnpublishedClip("ab", "s.wav") as unknown as Record<string, unknown>;
      const n = clips.setUnpublishedClip(5, "n.wav");
      return { sKeys: Object.keys(s).sort(), s0: s["0"], s1: s["1"], nKeys: Object.keys(n).sort() };
    });
    expect(out).toEqual({
      sKeys: ["0", "1", "fileName", "id", "ownerId"],
      s0: "a",
      s1: "b",
      nKeys: ["fileName", "id", "ownerId"],
    });
  });

  test("SU-19 current behavior: malformed calls still consume ids; the next valid call continues the sequence", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(null, "");
      clips.setUnpublishedClip(makeResult({ durationSeconds: Number.NaN }), 0);
      return clips.setUnpublishedClip(makeResult(), "tone.wav").id;
    });
    expect(out).toBe("clip-3");
  });
});

// ---------------------------------------------------------------------------
// getUnpublishedClip(): takes no parameters (same note as getCurrentUser).
// ---------------------------------------------------------------------------
test.describe("characterization: getUnpublishedClip()", () => {
  test("GG-1 current behavior: returns null for an empty store", async ({ page }) => {
    const out = await inBrowser(page, ({ clips }) => clips.getUnpublishedClip());
    expect(out).toBeNull();
  });

  test("GG-2 current behavior: returns the stored clip (same reference) after insertion", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const clip = clips.setUnpublishedClip(makeResult(), "tone.wav");
      const got = clips.getUnpublishedClip();
      return { same: got === clip, id: got?.id };
    });
    expect(out).toEqual({ same: true, id: "clip-1" });
  });

  test("GG-3 current behavior: returns the replacement clip after another insertion", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "first.wav");
      const second = clips.setUnpublishedClip(makeResult(), "second.wav");
      const got = clips.getUnpublishedClip();
      return { same: got === second, id: got?.id, fileName: got?.fileName };
    });
    expect(out).toEqual({ same: true, id: "clip-2", fileName: "second.wav" });
  });

  test("GG-4 current behavior: repeated calls return the same object reference", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      return clips.getUnpublishedClip() === clips.getUnpublishedClip();
    });
    expect(out).toBe(true);
  });

  test("GG-5 current behavior: returned object is the mutable stored reference; caller mutations change the store", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const returnedBySet = clips.setUnpublishedClip(makeResult(), "tone.wav") as unknown as Record<string, unknown>;
      const got = clips.getUnpublishedClip() as unknown as Record<string, unknown>;
      got.durationSeconds = 999;
      got.status = "published";
      got.ownerId = "user-2";
      const afterGetMutation = clips.getUnpublishedClip();
      returnedBySet.fileName = "renamed.wav";
      const afterSetMutation = clips.getUnpublishedClip();
      return {
        frozen: Object.isFrozen(got),
        afterGet: {
          durationSeconds: afterGetMutation?.durationSeconds,
          status: afterGetMutation?.status,
          ownerId: afterGetMutation?.ownerId,
        },
        afterSetFileName: afterSetMutation?.fileName,
      };
    });
    expect(out).toEqual({
      frozen: false,
      afterGet: { durationSeconds: 999, status: "published", ownerId: "user-2" },
      afterSetFileName: "renamed.wav",
    });
  });

  test("GG-6 current behavior: extra runtime arguments are ignored", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const empty = clips.getUnpublishedClip("clip-1", 42);
      const clip = clips.setUnpublishedClip(makeResult(), "tone.wav");
      return { empty, same: clips.getUnpublishedClip("clip-999") === clip };
    });
    expect(out).toEqual({ empty: null, same: true });
  });

  test("GG-7 current behavior: returns null again after removal", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      clips.removeUnpublishedClip();
      return clips.getUnpublishedClip();
    });
    expect(out).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// removeUnpublishedClip(): takes no parameters (same note as getCurrentUser).
// ---------------------------------------------------------------------------
test.describe("characterization: removeUnpublishedClip()", () => {
  test("RM-1 current behavior: removes an existing clip and returns undefined", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      const ret = clips.removeUnpublishedClip();
      return { retIsUndefined: ret === undefined, stored: clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ retIsUndefined: true, stored: null });
  });

  test("RM-2 current behavior: removing from an empty store does not throw and leaves null", async ({ page }) => {
    const out = await inBrowser(page, ({ clips }) => {
      let threw = false;
      try {
        clips.removeUnpublishedClip();
      } catch {
        threw = true;
      }
      return { threw, stored: clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ threw: false, stored: null });
  });

  test("RM-3 current behavior: repeated removal does not throw and stays null", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      let threw = false;
      try {
        clips.removeUnpublishedClip();
        clips.removeUnpublishedClip();
        clips.removeUnpublishedClip();
      } catch {
        threw = true;
      }
      return { threw, stored: clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ threw: false, stored: null });
  });

  test("RM-4 current behavior: id counter is not reset by removal (clip-1, remove, clip-2)", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      const first = clips.setUnpublishedClip(makeResult(), "a.wav").id;
      clips.removeUnpublishedClip();
      clips.removeUnpublishedClip();
      const second = clips.setUnpublishedClip(makeResult(), "b.wav").id;
      return [first, second];
    });
    expect(out).toEqual(["clip-1", "clip-2"]);
  });

  test("RM-5 current behavior: a previously held clip object keeps its data and audio after removal", async ({
    page,
  }) => {
    const out = await inBrowser(page, ({ clips, makeResult, makeFile }) => {
      const file = makeFile("keep.wav");
      const held = clips.setUnpublishedClip(makeResult({ audio: file }), "keep.wav");
      clips.removeUnpublishedClip();
      return { id: held.id, fileName: held.fileName, sameAudio: held.audio === file, stored: clips.getUnpublishedClip() };
    });
    expect(out).toEqual({ id: "clip-1", fileName: "keep.wav", sameAudio: true, stored: null });
  });

  test("RM-6 current behavior: extra runtime arguments are ignored (store is still cleared)", async ({ page }) => {
    const out = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "tone.wav");
      clips.removeUnpublishedClip("clip-999", { keep: true });
      return clips.getUnpublishedClip();
    });
    expect(out).toBeNull();
  });
});

// ---------------------------------------------------------------------------
// Page lifetime (S-7 decision 7: browser memory only).
// ---------------------------------------------------------------------------
test.describe("characterization: page lifetime", () => {
  test("PL-1 current behavior: a page reload clears the store and restarts ids at clip-1", async ({ page }) => {
    const before = await inBrowser(page, ({ clips, makeResult }) => {
      clips.setUnpublishedClip(makeResult(), "a.wav");
      return clips.setUnpublishedClip(makeResult(), "b.wav").id;
    });
    expect(before).toBe("clip-2");

    await page.reload();
    const after = await page.evaluate(async (modPath) => {
      const clips = await import(modPath);
      const stored = clips.getUnpublishedClip();
      const file = new File([new Uint8Array([1])], "c.wav", { type: "audio/wav" });
      const id = clips.setUnpublishedClip(
        { audio: file, durationSeconds: 5, mimeType: "audio/wav", status: "unpublished" },
        "c.wav",
      ).id;
      return { stored, id };
    }, CLIPS_MODULE);
    expect(after).toEqual({ stored: null, id: "clip-1" });
  });
});
