import { expect, test } from "../coverage-test";
import { makeWav } from "../rules/wav";

/**
 * S-7 / AC-7 integration tests.
 *
 * Exercises the story's upload validation logic (`/src/audio/upload.ts`)
 * together with the real temporary clip store data module (`/src/data/clips.ts`)
 * and duration formatter (`/src/utils/formatDuration.ts`) in Chromium's real
 * DOM/media environment, with no mocks between them.
 */

const UPLOAD_MODULE = "/src/audio/upload.ts";
const CLIPS_MODULE = "/src/data/clips.ts";
const FORMAT_MODULE = "/src/utils/formatDuration.ts";

test.use({
  launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] },
});

test.beforeEach(async ({ page, request }) => {
  // Final Milestone 5b: the clip store is the isolated test backend.
  expect((await request.post("/api/test/reset")).status()).toBe(204);
  await page.goto("/");
});

test.describe("S-7 integration: uploadAudio + clips data module", () => {
  test("valid upload passes uploadAudio, stores UnpublishedClip in clips.ts, and loads playable audio", async ({
    page,
  }) => {
    const wavBase64 = makeWav(5).toString("base64");

    const result = await page.evaluate(
      async ({ uploadPath, clipsPath, formatPath, base64Data }) => {
        const uploadMod = await import(uploadPath);
        const clipsMod = await import(clipsPath);
        const formatMod = await import(formatPath);

        const bytesOf = async (blob: Blob) => JSON.stringify(Array.from(new Uint8Array(await blob.arrayBuffer())));
        await clipsMod.removeUnpublishedClip();

        const binary = atob(base64Data);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) {
          bytes[i] = binary.charCodeAt(i);
        }
        const file = new File([bytes], "tone-integration.wav", { type: "audio/wav" });

        const uploadResult = await uploadMod.uploadAudio(file, { ownershipConfirmed: true });
        const returnedClip = await clipsMod.setUnpublishedClip(uploadResult, file.name, {
          ownershipConfirmed: true,
        });
        const storedClip = await clipsMod.getUnpublishedClip();
        const currentUser = await clipsMod.getCurrentUser();

        if (!storedClip) {
          throw new Error("Expected storedClip to be present after setUnpublishedClip");
        }

        // Verify the stored File plays cleanly via a real DOM <audio> element and object URL.
        const playbackUrl = URL.createObjectURL(storedClip.audio);
        const audioEl = document.createElement("audio");
        audioEl.src = playbackUrl;
        try {
          await new Promise<void>((resolve, reject) => {
            audioEl.addEventListener("loadedmetadata", () => resolve(), { once: true });
            audioEl.addEventListener("error", () => reject(new Error("Audio playback load failed")), {
              once: true,
            });
          });
          await audioEl.play();
          const startedPlaying = !audioEl.paused;
          audioEl.pause();

          return {
            // 5b (AM-07): re-read from the backend, so the clip is matched by id
            // and exact stored bytes instead of object reference.
            sameReturnedAndStoredClip:
              returnedClip.id === storedClip.id &&
              (await bytesOf(returnedClip.audio)) === (await bytesOf(storedClip.audio)),
            sameFileBytes: (await bytesOf(storedClip.audio)) === (await bytesOf(file)),
            id: storedClip.id,
            ownerId: storedClip.ownerId,
            currentUserId: currentUser.id,
            fileName: storedClip.fileName,
            mimeType: storedClip.mimeType,
            status: storedClip.status,
            durationSeconds: storedClip.durationSeconds,
            formattedDuration: formatMod.formatDuration(storedClip.durationSeconds),
            elementDuration: audioEl.duration,
            startedPlaying,
          };
        } finally {
          audioEl.removeAttribute("src");
          audioEl.load();
          URL.revokeObjectURL(playbackUrl);
          await clipsMod.removeUnpublishedClip();
        }
      },
      {
        uploadPath: UPLOAD_MODULE,
        clipsPath: CLIPS_MODULE,
        formatPath: FORMAT_MODULE,
        base64Data: wavBase64,
      },
    );

    expect(result.sameReturnedAndStoredClip).toBe(true);
    expect(result.sameFileBytes).toBe(true);
    expect(result.id).toMatch(/^clip-\d+$/);
    expect(result.ownerId).toBe(result.currentUserId);
    expect(result.fileName).toBe("tone-integration.wav");
    expect(result.mimeType).toBe("audio/wav");
    expect(result.status).toBe("unpublished");
    expect(Math.abs(result.durationSeconds - 5)).toBeLessThan(0.05);
    expect(Math.abs(result.elementDuration - 5)).toBeLessThan(0.05);
    expect(result.formattedDuration).toBe("0:05");
    expect(result.startedPlaying).toBe(true);
  });

  test("rejected upload preserves stored clip; second valid upload replaces it with new id; remove clears store", async ({
    page,
  }) => {
    const firstBase64 = makeWav(5).toString("base64");
    const secondBase64 = makeWav(3).toString("base64");
    const longBase64 = makeWav(61).toString("base64");

    const outcome = await page.evaluate(
      async ({ uploadPath, clipsPath, firstB64, secondB64, longB64 }) => {
        const uploadMod = await import(uploadPath);
        const clipsMod = await import(clipsPath);

        const toFile = (b64: string, name: string, type: string) => {
          const bin = atob(b64);
          const bytes = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) {
            bytes[i] = bin.charCodeAt(i);
          }
          return new File([bytes], name, { type });
        };

        const bytesOf = async (blob: Blob) => JSON.stringify(Array.from(new Uint8Array(await blob.arrayBuffer())));
        const confirmed = { ownershipConfirmed: true };
        await clipsMod.removeUnpublishedClip();

        // 1. Store first valid clip.
        const firstFile = toFile(firstB64, "first.wav", "audio/wav");
        const firstResult = await uploadMod.uploadAudio(firstFile, { ownershipConfirmed: true });
        const firstClip = await clipsMod.setUnpublishedClip(firstResult, firstFile.name, confirmed);

        // 2. Attempt rejected uploads (over-duration and unsupported format); store must stay unchanged.
        const rejectedErrors: string[] = [];
        for (const badFile of [
          toFile(longB64, "too-long.wav", "audio/wav"),
          toFile(firstB64, "bad.ogg", "audio/ogg"),
        ]) {
          try {
            const res = await uploadMod.uploadAudio(badFile, { ownershipConfirmed: true });
            await clipsMod.setUnpublishedClip(res, badFile.name, confirmed);
          } catch (err: unknown) {
            rejectedErrors.push((err as Error).name);
          }
        }

        const afterRejectClip = await clipsMod.getUnpublishedClip();

        // 3. Store second valid clip; must replace the first with a distinct id.
        const secondFile = toFile(secondB64, "second.wav", "audio/wav");
        const secondResult = await uploadMod.uploadAudio(secondFile, { ownershipConfirmed: true });
        const secondClip = await clipsMod.setUnpublishedClip(secondResult, secondFile.name, confirmed);
        const afterReplaceClip = await clipsMod.getUnpublishedClip();

        // 4. Remove clears the store back to null.
        await clipsMod.removeUnpublishedClip();
        const afterRemoveClip = await clipsMod.getUnpublishedClip();

        return {
          rejectedErrors,
          // 5b (AM-07): matched by id and exact stored bytes instead of reference.
          preservedAfterReject:
            afterRejectClip !== null &&
            afterRejectClip.id === firstClip.id &&
            (await bytesOf(afterRejectClip.audio)) === (await bytesOf(firstFile)),
          firstId: firstClip.id,
          secondId: secondClip.id,
          replacedWithSecond:
            afterReplaceClip !== null &&
            afterReplaceClip.id === secondClip.id &&
            (await bytesOf(afterReplaceClip.audio)) === (await bytesOf(secondFile)),
          replacedFileName: afterReplaceClip?.fileName ?? null,
          replacedDuration: afterReplaceClip?.durationSeconds ?? null,
          afterRemoveClip,
        };
      },
      {
        uploadPath: UPLOAD_MODULE,
        clipsPath: CLIPS_MODULE,
        firstB64: firstBase64,
        secondB64: secondBase64,
        longB64: longBase64,
      },
    );

    expect(outcome.rejectedErrors).toEqual(["DurationLimitError", "UnsupportedFormatError"]);
    expect(outcome.preservedAfterReject).toBe(true);
    expect(outcome.secondId).not.toBe(outcome.firstId);
    expect(outcome.replacedWithSecond).toBe(true);
    expect(outcome.replacedFileName).toBe("second.wav");
    expect(Math.abs((outcome.replacedDuration ?? 0) - 3)).toBeLessThan(0.05);
    expect(outcome.afterRemoveClip).toBeNull();
  });
});
