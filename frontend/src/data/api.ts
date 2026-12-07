// Typed HTTP client for the Yappify backend (docs/backend-design.md §5 and §7).
//
// Every call uses a relative `/api/...` path; Vite proxies it to FastAPI
// (frontend/vite.config.ts). Only the browser `fetch` API is used.
//
// A call ends in exactly one of three outcomes:
// 1. a 2xx response (success);
// 2. an HTTP response carrying the §5 error envelope: an explicit server
//    rejection (`ApiRejectionError`). VR-01/VR-02 reject before the write
//    transaction, so nothing was committed (INV-10);
// 3. no usable response (network failure, abort, non-JSON proxy error):
//    the outcome is unknown (`OutcomeUnknownError`). The server may have
//    committed before the connection failed, so callers must not report a
//    definitive failure.

import {
  DurationLimitError,
  FileSizeLimitError,
  InvalidAudioError,
  OwnershipNotConfirmedError,
  UnsupportedFormatError,
  UploadError,
  UploadFailedError,
} from "../audio/upload";

export type ErrorCode =
  | "VALIDATION_ERROR"
  | "OWNERSHIP_NOT_CONFIRMED"
  | "UNSUPPORTED_FORMAT"
  | "FILE_TOO_LARGE"
  | "UPLOAD_FAILED"
  | "INVALID_AUDIO"
  | "DURATION_LIMIT"
  | "CLIP_NOT_FOUND"
  | "STORAGE_FAILED"
  | "DECODER_UNAVAILABLE"
  | "INTERNAL_ERROR";

const ERROR_CODES: ReadonlySet<string> = new Set<ErrorCode>([
  "VALIDATION_ERROR",
  "OWNERSHIP_NOT_CONFIRMED",
  "UNSUPPORTED_FORMAT",
  "FILE_TOO_LARGE",
  "UPLOAD_FAILED",
  "INVALID_AUDIO",
  "DURATION_LIMIT",
  "CLIP_NOT_FOUND",
  "STORAGE_FAILED",
  "DECODER_UNAVAILABLE",
  "INTERNAL_ERROR",
]);

/** §5 error envelope. */
export interface ApiErrorBody {
  error: {
    code: ErrorCode;
    message: string;
    details: Record<string, unknown> | null;
  };
}

/** E2 response. */
export interface CurrentUserResponse {
  id: string;
  displayName: string;
}

/** E3/E4 response (UploadClipResponse, §7). */
export interface UploadClipResponse {
  id: string;
  ownerId: string;
  status: "unpublished";
  source: "upload";
  mimeType: "audio/mpeg" | "audio/wav" | "audio/mp4";
  fileName: string;
  durationSeconds: number;
  byteSize: number;
  audioUrl: string;
  createdAt: string;
}

/** E6/E7 response (RecordingClipResponse, §7). */
export interface RecordingClipResponse {
  id: string;
  ownerId: string;
  status: "unpublished";
  source: "recording";
  mimeType: "audio/webm" | "audio/ogg" | "audio/mp4" | "audio/wav" | "audio/mpeg";
  durationSeconds: number;
  byteSize: number;
  audioUrl: string;
  createdAt: string;
}

/** The server answered with the §5 error envelope: an explicit rejection. */
export class ApiRejectionError extends Error {
  constructor(
    readonly status: number,
    readonly code: ErrorCode,
    message: string,
    readonly details: Record<string, unknown> | null,
  ) {
    super(message);
    this.name = "ApiRejectionError";
  }
}

/** No usable response was received; the server may or may not have acted. */
export class OutcomeUnknownError extends Error {
  constructor(message = "No usable response was received from the server.") {
    super(message);
    this.name = "OutcomeUnknownError";
  }
}

function isErrorEnvelope(value: unknown): value is ApiErrorBody {
  if (typeof value !== "object" || value === null) return false;
  const error = (value as { error?: unknown }).error;
  if (typeof error !== "object" || error === null) return false;
  const { code, message } = error as { code?: unknown; message?: unknown };
  return typeof code === "string" && ERROR_CODES.has(code) && typeof message === "string";
}

/**
 * Sends a request and returns the 2xx response. Throws `ApiRejectionError`
 * for an error envelope and `OutcomeUnknownError` when no usable response
 * arrived.
 */
export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(path, { cache: "no-store", ...init });
  } catch {
    throw new OutcomeUnknownError();
  }
  if (response.ok) return response;

  let body: unknown;
  try {
    body = await response.json();
  } catch {
    throw new OutcomeUnknownError(`HTTP ${response.status} without an API error body.`);
  }
  if (!isErrorEnvelope(body)) {
    throw new OutcomeUnknownError(`HTTP ${response.status} without an API error body.`);
  }
  throw new ApiRejectionError(
    response.status,
    body.error.code,
    body.error.message,
    body.error.details ?? null,
  );
}

/** Sends a request and parses a JSON 2xx body. */
export async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiFetch(path, init);
  try {
    return (await response.json()) as T;
  } catch {
    throw new OutcomeUnknownError("The server response could not be read.");
  }
}

/** Downloads a clip's stored audio bytes (E8) into a Blob. */
export async function fetchAudioBlob(audioUrl: string): Promise<Blob> {
  const response = await apiFetch(audioUrl);
  try {
    return await response.blob();
  } catch {
    throw new OutcomeUnknownError("The audio response could not be read.");
  }
}

/** Maps an API failure to the user-facing S-7 error class (§5 table, OQ-3). */
export function toUploadError(err: unknown): UploadError {
  if (err instanceof UploadError) return err;
  if (err instanceof ApiRejectionError) {
    switch (err.code) {
      case "OWNERSHIP_NOT_CONFIRMED":
        return new OwnershipNotConfirmedError();
      case "UNSUPPORTED_FORMAT":
        return new UnsupportedFormatError();
      case "FILE_TOO_LARGE":
        return new FileSizeLimitError();
      case "INVALID_AUDIO":
        return new InvalidAudioError();
      case "DURATION_LIMIT":
        return new DurationLimitError();
      default:
        return new UploadFailedError();
    }
  }
  return new UploadFailedError();
}

/** True when both blobs hold exactly the same bytes (full comparison). */
export async function blobsHaveSameBytes(a: Blob, b: Blob): Promise<boolean> {
  if (a.size !== b.size) return false;
  const [x, y] = await Promise.all([a.arrayBuffer(), b.arrayBuffer()]);
  const va = new Uint8Array(x);
  const vb = new Uint8Array(y);
  for (let i = 0; i < va.length; i++) {
    if (va[i] !== vb[i]) return false;
  }
  return true;
}

/** Numeric part of a `clip-<n>` id, or null. */
export function clipNumber(id: string): number | null {
  const match = /^clip-([1-9][0-9]*)$/.exec(id);
  return match ? Number(match[1]) : null;
}
