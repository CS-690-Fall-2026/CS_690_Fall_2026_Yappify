// Clip data module backed by the Yappify API (Final Milestone Deliverable 5b;
// docs/backend-design.md §5 E2–E8, AM-01, AM-02, AM-07, OQ-2, OQ-3, OQ-11, OQ-12).
//
// Replaces the Milestone 2 browser-memory store. The legacy synchronous module
// and its characterization baseline are preserved in git at commit
// b9cd22438b29a788e8d78b764be765f2f0ddd32d.
//
// - The four legacy exports keep their names and are now asynchronous.
// - Clip data is persisted by the backend (SQLite) and survives refreshes and
//   restarts. Every call returns fresh objects; nothing is cached here.
// - Audio is returned as a Blob holding the stored bytes from E8, so callers
//   keep playing it through `blob:` URLs.
// - An explicit server rejection is final; a missing response is an unknown
//   outcome and is reconciled against the backend before anything is reported.

import { UploadFailedError, type UploadOptions, type UploadResult } from "../audio/upload";
import type { RecordedClip } from "../audio/recorder";
import {
  ApiRejectionError,
  OutcomeUnknownError,
  apiFetch,
  apiJson,
  blobsHaveSameBytes,
  clipNumber,
  fetchAudioBlob,
  toUploadError,
  type CurrentUserResponse,
  type RecordingClipResponse,
  type UploadClipResponse,
} from "./api";

/** The signed-in user. Mocked by the backend until authentication exists (OQ-12). */
export interface CurrentUser {
  id: string;
  displayName: string;
}

/** The current unpublished upload, with its stored audio bytes. */
export interface UnpublishedClip extends UploadResult {
  id: string;
  ownerId: string;
  fileName: string;
}

/** Upload metadata without audio (used when the audio bytes could not be loaded). */
export type UnpublishedClipMetadata = Omit<UnpublishedClip, "audio">;

/** A recording persisted by the backend (E6/E7). */
export interface SavedRecording {
  id: string;
  ownerId: string;
  status: "unpublished";
  mimeType: RecordingClipResponse["mimeType"];
  durationSeconds: number;
  byteSize: number;
  audioUrl: string;
  createdAt: string;
}

/** A persisted recording together with its stored audio bytes. */
export interface PersistedRecording extends SavedRecording {
  audio: Blob;
}

/** The upload is saved, but its audio bytes (E8) could not be downloaded. */
export class PlaybackUnavailableError extends Error {
  constructor(readonly clip: UnpublishedClipMetadata) {
    super("Your clip was saved, but its audio could not be loaded.");
    this.name = "PlaybackUnavailableError";
  }
}

/**
 * No usable response arrived and the backend state could not prove what
 * happened. The change may still have been applied (or may still be applied).
 * `check()` re-reads the backend; it resolves once the change is confirmed and
 * throws another `SaveOutcomeUnknownError` while it remains unconfirmed.
 */
export class SaveOutcomeUnknownError<T> extends Error {
  constructor(readonly check: () => Promise<T>) {
    super("We couldn't confirm whether your change was saved.");
    this.name = "SaveOutcomeUnknownError";
  }
}

/** The backend explicitly rejected a recording; it was not saved. */
export class RecordingSaveError extends Error {
  constructor(readonly code: string | null = null) {
    super("Recording not saved. You can still play it here.");
    this.name = "RecordingSaveError";
  }
}

/** A newer recording replaced this one before it was sent; it was never sent. */
export class RecordingSupersededError extends Error {
  constructor() {
    super("A newer recording replaced this one before it was saved.");
    this.name = "RecordingSupersededError";
  }
}

/** The saved recording could not be loaded. */
export class RecordingLoadError extends Error {
  constructor() {
    super("Saved recording could not be loaded.");
    this.name = "RecordingLoadError";
  }
}

// ---------------------------------------------------------------------------
// Current user (E2)
// ---------------------------------------------------------------------------

/** Returns the backend's mock current user as a new object. */
export async function getCurrentUser(): Promise<CurrentUser> {
  try {
    const user = await apiJson<CurrentUserResponse>("/api/users/me");
    return { id: String(user.id), displayName: user.displayName };
  } catch {
    throw new UploadFailedError();
  }
}

// ---------------------------------------------------------------------------
// Uploads (E3, E4, E5, E8)
// ---------------------------------------------------------------------------

function toUploadMetadata(meta: UploadClipResponse): UnpublishedClipMetadata {
  return {
    id: meta.id,
    ownerId: String(meta.ownerId),
    fileName: meta.fileName,
    durationSeconds: meta.durationSeconds,
    mimeType: meta.mimeType,
    status: meta.status,
  };
}

function toUnpublishedClip(meta: UploadClipResponse, audio: Blob): UnpublishedClip {
  return { ...toUploadMetadata(meta), audio };
}

function isNotFound(err: unknown): boolean {
  return err instanceof ApiRejectionError && err.status === 404 && err.code === "CLIP_NOT_FOUND";
}

/** Numeric id of the current upload/recording, 0 if none, or null if unknown. */
async function currentClipNumber(path: string): Promise<number | null> {
  try {
    const meta = await apiJson<{ id: string }>(path);
    return clipNumber(meta.id);
  } catch (err) {
    return isNotFound(err) ? 0 : null;
  }
}

/**
 * Confirms an upload whose response was lost: the current upload must be
 * newer than the one seen before the request AND hold exactly the selected
 * bytes. Anything else is inconclusive, because the request may still commit.
 */
async function reconcileUpload(baseline: number | null, audio: Blob): Promise<UnpublishedClip> {
  try {
    const meta = await apiJson<UploadClipResponse>("/api/uploads/current");
    const current = clipNumber(meta.id);
    if (baseline !== null && current !== null && current > baseline) {
      const stored = await fetchAudioBlob(meta.audioUrl);
      if (await blobsHaveSameBytes(stored, audio)) {
        return toUnpublishedClip(meta, stored);
      }
    }
  } catch {
    // Inconclusive: fall through.
  }
  throw new SaveOutcomeUnknownError<UnpublishedClip>(() => reconcileUpload(baseline, audio));
}

/**
 * Uploads an accepted file as the current unpublished clip (E3) and returns it
 * with the stored bytes (E8). The previous upload is replaced by the server.
 *
 * Throws an `UploadError` subclass for explicit rejections (nothing changed),
 * `PlaybackUnavailableError` when the upload was saved but its audio could not
 * be downloaded, and `SaveOutcomeUnknownError` when the outcome is unknown.
 */
export async function setUnpublishedClip(
  result: UploadResult,
  fileName: string,
  options: UploadOptions,
): Promise<UnpublishedClip> {
  // Malformed input is rejected locally, before any request.
  if (typeof result !== "object" || result === null || !(result.audio instanceof Blob)) {
    throw new UploadFailedError();
  }
  if (typeof fileName !== "string") {
    throw new UploadFailedError();
  }
  const audio = result.audio;
  const ownershipConfirmed = options?.ownershipConfirmed === true;

  // Seen before the request, so a lost response can be reconciled.
  const baseline = await currentClipNumber("/api/uploads/current");

  let meta: UploadClipResponse;
  try {
    meta = await apiJson<UploadClipResponse>(
      `/api/uploads?fileName=${encodeURIComponent(fileName)}&ownershipConfirmed=${ownershipConfirmed}`,
      {
        method: "POST",
        headers: { "Content-Type": audio.type || "application/octet-stream" },
        body: audio,
      },
    );
  } catch (err) {
    if (err instanceof OutcomeUnknownError) {
      return reconcileUpload(baseline, audio);
    }
    throw toUploadError(err);
  }

  try {
    return toUnpublishedClip(meta, await fetchAudioBlob(meta.audioUrl));
  } catch {
    throw new PlaybackUnavailableError(toUploadMetadata(meta));
  }
}

/**
 * Returns the current unpublished upload with its stored bytes, or null.
 * Throws `PlaybackUnavailableError` when the metadata loaded but the audio did
 * not, and `UploadFailedError` when the upload could not be loaded.
 */
export async function getUnpublishedClip(): Promise<UnpublishedClip | null> {
  let meta: UploadClipResponse;
  try {
    meta = await apiJson<UploadClipResponse>("/api/uploads/current");
  } catch (err) {
    if (isNotFound(err)) return null;
    throw new UploadFailedError();
  }
  try {
    return toUnpublishedClip(meta, await fetchAudioBlob(meta.audioUrl));
  } catch {
    throw new PlaybackUnavailableError(toUploadMetadata(meta));
  }
}

async function reconcileRemoval(): Promise<void> {
  try {
    await apiJson<UploadClipResponse>("/api/uploads/current");
  } catch (err) {
    if (isNotFound(err)) return;
  }
  // Still present, or unreadable: the delete may still be applied.
  throw new SaveOutcomeUnknownError<void>(reconcileRemoval);
}

/**
 * Removes the current unpublished upload (E5, idempotent). Throws
 * `UploadFailedError` on an explicit failure and `SaveOutcomeUnknownError`
 * when the outcome is unknown.
 */
export async function removeUnpublishedClip(): Promise<void> {
  try {
    await apiFetch("/api/uploads/current", { method: "DELETE" });
  } catch (err) {
    if (err instanceof OutcomeUnknownError) {
      return reconcileRemoval();
    }
    throw new UploadFailedError();
  }
}

// ---------------------------------------------------------------------------
// Recordings (E6, E7, E8)
// ---------------------------------------------------------------------------

function toSavedRecording(meta: RecordingClipResponse): SavedRecording {
  return {
    id: meta.id,
    ownerId: String(meta.ownerId),
    status: meta.status,
    mimeType: meta.mimeType,
    durationSeconds: meta.durationSeconds,
    byteSize: meta.byteSize,
    audioUrl: meta.audioUrl,
    createdAt: meta.createdAt,
  };
}

/** Identifies the unconfirmed save that is blocking the queue. */
interface BlockTicket {
  baseline: number | null;
  audio: Blob;
}

/**
 * A recording's save outcome is unknown: the request may still be committed
 * by the server. Newer saves from this page wait (they are not sent) until
 * `check()` confirms this save. An inconclusive observation never releases
 * the queue, because releasing it could let this older request overwrite a
 * newer recording. Reloading the page starts a new, empty queue (the
 * ordering guarantee covers one page lifetime in one tab).
 */
export class RecordingOutcomeUnknownError extends Error {
  constructor(private readonly ticket: BlockTicket) {
    super("We couldn't confirm whether this recording was saved.");
    this.name = "RecordingOutcomeUnknownError";
  }

  /**
   * Re-reads the backend. Resolves (and lets newer saves proceed) only when
   * this save is confirmed; otherwise throws another
   * `RecordingOutcomeUnknownError` and the queue stays blocked.
   */
  async check(): Promise<SavedRecording> {
    const saved = await confirmRecording(this.ticket);
    if (saved) {
      if (blockedBy === this.ticket) {
        blockedBy = null;
        pumpRecordingQueue();
      }
      return saved;
    }
    throw new RecordingOutcomeUnknownError(this.ticket);
  }
}

async function confirmRecording(ticket: BlockTicket): Promise<SavedRecording | null> {
  try {
    const meta = await apiJson<RecordingClipResponse>("/api/recordings/current");
    const current = clipNumber(meta.id);
    if (ticket.baseline !== null && current !== null && current > ticket.baseline) {
      const stored = await fetchAudioBlob(meta.audioUrl);
      if (await blobsHaveSameBytes(stored, ticket.audio)) return toSavedRecording(meta);
    }
  } catch {
    // Inconclusive.
  }
  return null;
}

interface QueuedRecording {
  clip: RecordedClip;
  resolve: (saved: SavedRecording) => void;
  reject: (err: unknown) => void;
}

let recordingInFlight = false;
let pendingRecording: QueuedRecording | null = null;
let blockedBy: BlockTicket | null = null;

async function sendRecording(clip: RecordedClip): Promise<SavedRecording> {
  if (typeof clip !== "object" || clip === null || !(clip.audio instanceof Blob)) {
    throw new RecordingSaveError();
  }
  const audio = clip.audio;
  const baseline = await currentClipNumber("/api/recordings/current");
  try {
    const meta = await apiJson<RecordingClipResponse>("/api/recordings", {
      method: "POST",
      headers: { "Content-Type": clip.mimeType || "application/octet-stream" },
      body: audio,
    });
    return toSavedRecording(meta);
  } catch (err) {
    if (err instanceof OutcomeUnknownError) {
      const ticket: BlockTicket = { baseline, audio };
      const confirmed = await confirmRecording(ticket);
      if (confirmed) return confirmed;
      blockedBy = ticket;
      throw new RecordingOutcomeUnknownError(ticket);
    }
    throw new RecordingSaveError(err instanceof ApiRejectionError ? err.code : null);
  }
}

function pumpRecordingQueue(): void {
  if (recordingInFlight || blockedBy !== null || pendingRecording === null) return;
  const item = pendingRecording;
  pendingRecording = null;
  recordingInFlight = true;
  sendRecording(item.clip).then(
    (saved) => {
      recordingInFlight = false;
      item.resolve(saved);
      pumpRecordingQueue();
    },
    (err: unknown) => {
      recordingInFlight = false;
      item.reject(err);
      pumpRecordingQueue();
    },
  );
}

/**
 * Saves a completed recording as the current recording (E6).
 *
 * Saves from this tab are serialized: at most one request is in flight, and a
 * newer recording replaces any recording still waiting to be sent (which then
 * rejects with `RecordingSupersededError`). A save whose outcome is unknown
 * blocks later saves until it is confirmed, so an older request cannot
 * overwrite a newer recording. Other tabs and page loads are not coordinated.
 */
export function saveRecordingClip(clip: RecordedClip): Promise<SavedRecording> {
  return new Promise<SavedRecording>((resolve, reject) => {
    if (pendingRecording !== null) {
      pendingRecording.reject(new RecordingSupersededError());
    }
    pendingRecording = { clip, resolve, reject };
    pumpRecordingQueue();
  });
}

/** Returns the current recording with its stored bytes, or null. */
export async function getCurrentRecordingClip(): Promise<PersistedRecording | null> {
  let meta: RecordingClipResponse;
  try {
    meta = await apiJson<RecordingClipResponse>("/api/recordings/current");
  } catch (err) {
    if (isNotFound(err)) return null;
    throw new RecordingLoadError();
  }
  try {
    return { ...toSavedRecording(meta), audio: await fetchAudioBlob(meta.audioUrl) };
  } catch {
    throw new RecordingLoadError();
  }
}
