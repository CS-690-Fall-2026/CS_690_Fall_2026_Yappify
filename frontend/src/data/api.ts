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

import { readStoredUserId } from "../auth/session";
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
  | "UNAUTHORIZED"
  | "FORBIDDEN"
  | "USER_NOT_FOUND"
  | "FOLLOW_NOT_FOUND"
  | "COMMENT_NOT_FOUND"
  | "LIKE_NOT_FOUND"
  | "CONFLICT"
  | "STORAGE_FAILED"
  | "DECODER_UNAVAILABLE"
  | "INTERNAL_ERROR"
  | "TRANSCRIPTION_NOT_RETRYABLE"
  | "TRANSCRIPTION_DISABLED";

const ERROR_CODES: ReadonlySet<string> = new Set<ErrorCode>([
  "VALIDATION_ERROR",
  "OWNERSHIP_NOT_CONFIRMED",
  "UNSUPPORTED_FORMAT",
  "FILE_TOO_LARGE",
  "UPLOAD_FAILED",
  "INVALID_AUDIO",
  "DURATION_LIMIT",
  "CLIP_NOT_FOUND",
  "UNAUTHORIZED",
  "FORBIDDEN",
  "USER_NOT_FOUND",
  "FOLLOW_NOT_FOUND",
  "COMMENT_NOT_FOUND",
  "LIKE_NOT_FOUND",
  "CONFLICT",
  "STORAGE_FAILED",
  "DECODER_UNAVAILABLE",
  "INTERNAL_ERROR",
  "TRANSCRIPTION_NOT_RETRYABLE",
  "TRANSCRIPTION_DISABLED",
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

/** Full user account returned by /api/users endpoints. */
export interface UserResponse {
  id: string;
  username: string;
  displayName: string;
  createdAt: string;
  lastLoginAt: string | null;
}

/** Follow relationship record returned by /api/users/{id}/follow* endpoints. */
export interface FollowResponse {
  id: number;
  followerId: string;
  followedId: string;
  createdAt: string;
}

/** Published audio clip metadata returned by /api/clips endpoints. */
export interface ClipResponse {
  id: string;
  ownerId: string;
  title: string;
  description: string | null;
  transcript: string | null;
  mimeType: "audio/mpeg" | "audio/wav" | "audio/mp4";
  fileName: string;
  durationSeconds: number;
  byteSize: number;
  audioUrl: string;
  createdAt: string;
  likeCount: number;
  commentCount: number;
  /** Always false for a logged-out reader; the banner counts saved likes separately. */
  likedByMe: boolean;
}

/** Comment representation returned by /api/clips/{id}/comments endpoints. */
export interface CommentResponse {
  id: number;
  userId: string;
  clipId: string;
  text: string;
  createdAt: string;
}

/** Like representation returned by /api/clips/{id}/likes endpoints. */
export interface LikeResponse {
  id: number;
  userId: string;
  clipId: string;
  createdAt: string;
}

/** Committed like state returned by the idempotent PUT/DELETE like sub-resource. */
export interface ClipLikeState {
  likedByMe: boolean;
  likeCount: number;
}

/** Standard paginated list response wrapper. */
export interface PaginatedResponse<T> {
  items: T[];
  page: number;
  pageSize: number;
  total: number;
  totalPages: number;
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
 * The signed-in viewer, sent on every request so GETs can fill per-viewer fields such as
 * `likedByMe`. AuthContext keeps this in sync; requests that already name a user win.
 */
let currentViewerId: string | null = null;

export function setViewerId(userId: string | null): void {
  currentViewerId = userId;
}

/**
 * Sends a request and returns the 2xx response. Throws `ApiRejectionError`
 * for an error envelope and `OutcomeUnknownError` when no usable response
 * arrived.
 */
export async function apiFetch(path: string, init?: RequestInit): Promise<Response> {
  const headers = new Headers(init?.headers);
  // `AuthContext` keeps `currentViewerId` in step, but its restore effect runs after a child's
  // first fetch, so a reload would otherwise send the first feed request anonymously. The stored
  // id is the same value AuthContext is about to load.
  const storedViewerId = currentViewerId === null ? readStoredUserId() : null;
  const viewerId = currentViewerId ?? storedViewerId;
  const injectedFromStorage = storedViewerId !== null && !headers.has("X-User-Id");
  if (viewerId && !headers.has("X-User-Id")) {
    headers.set("X-User-Id", viewerId);
  }
  let response: Response;
  try {
    response = await fetch(path, { cache: "no-store", ...init, headers });
    if (response.status === 401 && injectedFromStorage) {
      // The stored id is stale (account deleted on another device, or a recreated database).
      // AuthContext clears it when its restore fails; retry this read anonymously so the page
      // still renders instead of failing before that lands.
      response = await fetch(path, {
        cache: "no-store",
        ...init,
        headers: new Headers(init?.headers),
      });
    }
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

/** Format any API or unknown error into a clear, user-facing string. */
export function formatApiError(err: unknown, fallback = "Request failed. Please try again."): string {
  if (err instanceof ApiRejectionError) {
    if (err.code === "VALIDATION_ERROR" && err.details && Array.isArray(err.details.fields)) {
      const firstField = err.details.fields[0] as { msg?: unknown; loc?: unknown } | undefined;
      if (firstField && typeof firstField.msg === "string" && firstField.msg.trim()) {
        return firstField.msg;
      }
    }
    return err.message || fallback;
  }
  if (err instanceof Error && err.message.trim()) {
    return err.message;
  }
  return fallback;
}

function authHeaders(authUserId?: string | null): Record<string, string> {
  if (authUserId === undefined || authUserId === null) return {};
  return { "X-User-Id": String(authUserId) };
}

function paginationQuery(page: number, pageSize: number): string {
  return `page=${encodeURIComponent(page)}&pageSize=${encodeURIComponent(pageSize)}`;
}

// ---------------------------------------------------------------------------
// Users & Authentication
// ---------------------------------------------------------------------------

/** Register a new user account (POST /api/users). */
export async function registerUser(payload: {
  username: string;
  displayName?: string;
}): Promise<UserResponse> {
  return apiJson<UserResponse>("/api/users", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

/** Passwordless login by username or userId (POST /api/users/login). */
export async function loginUser(payload: {
  username?: string;
  userId?: string;
}): Promise<UserResponse> {
  return apiJson<UserResponse>("/api/users/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

/** List paginated users (GET /api/users). */
export async function listUsers(page = 1, pageSize = 20): Promise<PaginatedResponse<UserResponse>> {
  return apiJson<PaginatedResponse<UserResponse>>(`/api/users?${paginationQuery(page, pageSize)}`);
}

/** Fetch a single user profile by ID (GET /api/users/{userId}). */
export async function getUser(userId: string): Promise<UserResponse> {
  return apiJson<UserResponse>(`/api/users/${encodeURIComponent(userId)}`);
}

/** Update the authenticated user's profile (PATCH /api/users/{userId}). */
export async function updateUser(
  userId: string,
  payload: { username?: string; displayName?: string },
  authUserId: string,
): Promise<UserResponse> {
  return apiJson<UserResponse>(`/api/users/${encodeURIComponent(userId)}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(authUserId),
    },
    body: JSON.stringify(payload),
  });
}

/** Delete the authenticated user's account (DELETE /api/users/{userId}). */
export async function deleteUser(userId: string, authUserId: string): Promise<void> {
  await apiFetch(`/api/users/${encodeURIComponent(userId)}`, {
    method: "DELETE",
    headers: authHeaders(authUserId),
  });
}

// ---------------------------------------------------------------------------
// Follows
// ---------------------------------------------------------------------------

/** Follow another user (POST /api/users/{userId}/follow). */
export async function followUser(targetUserId: string, authUserId: string): Promise<FollowResponse> {
  return apiJson<FollowResponse>(`/api/users/${encodeURIComponent(targetUserId)}/follow`, {
    method: "POST",
    headers: authHeaders(authUserId),
  });
}

/** Unfollow another user (DELETE /api/users/{userId}/follow). */
export async function unfollowUser(targetUserId: string, authUserId: string): Promise<void> {
  await apiFetch(`/api/users/${encodeURIComponent(targetUserId)}/follow`, {
    method: "DELETE",
    headers: authHeaders(authUserId),
  });
}

/** List paginated followers of a user (GET /api/users/{userId}/followers). */
export async function listFollowers(
  userId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<FollowResponse>> {
  return apiJson<PaginatedResponse<FollowResponse>>(
    `/api/users/${encodeURIComponent(userId)}/followers?${paginationQuery(page, pageSize)}`,
  );
}

/** List paginated users followed by a user (GET /api/users/{userId}/following). */
export async function listFollowing(
  userId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<FollowResponse>> {
  return apiJson<PaginatedResponse<FollowResponse>>(
    `/api/users/${encodeURIComponent(userId)}/following?${paginationQuery(page, pageSize)}`,
  );
}

// ---------------------------------------------------------------------------
// Published Clips
// ---------------------------------------------------------------------------

/** Upload a new published clip (POST /api/clips). */
export async function uploadPublishedClip(
  params: {
    file: File;
    title: string;
    description?: string;
    transcript?: string;
  },
  authUserId: string,
): Promise<ClipResponse> {
  const formData = new FormData();
  formData.append("file", params.file);
  formData.append("title", params.title);
  if (params.description !== undefined && params.description.trim() !== "") {
    formData.append("description", params.description);
  }
  if (params.transcript !== undefined && params.transcript.trim() !== "") {
    formData.append("transcript", params.transcript);
  }
  return apiJson<ClipResponse>("/api/clips", {
    method: "POST",
    headers: authHeaders(authUserId),
    body: formData,
  });
}

/** List all published clips with pagination (GET /api/clips). */
export async function listClips(page = 1, pageSize = 20): Promise<PaginatedResponse<ClipResponse>> {
  return apiJson<PaginatedResponse<ClipResponse>>(`/api/clips?${paginationQuery(page, pageSize)}`);
}

/** List published clips for a specific user (GET /api/users/{userId}/clips). */
export async function listUserClips(
  userId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<ClipResponse>> {
  return apiJson<PaginatedResponse<ClipResponse>>(
    `/api/users/${encodeURIComponent(userId)}/clips?${paginationQuery(page, pageSize)}`,
  );
}

/** Get metadata for a single clip (GET /api/clips/{clipId}). */
export async function getClip(clipId: string): Promise<ClipResponse> {
  return apiJson<ClipResponse>(`/api/clips/${encodeURIComponent(clipId)}`);
}

/** Delete an owned published clip (DELETE /api/clips/{clipId}). */
export async function deleteClip(clipId: string, authUserId: string): Promise<void> {
  await apiFetch(`/api/clips/${encodeURIComponent(clipId)}`, {
    method: "DELETE",
    headers: authHeaders(authUserId),
  });
}

// ---------------------------------------------------------------------------
// Comments & Likes
// ---------------------------------------------------------------------------

/** List paginated comments for a clip (GET /api/clips/{clipId}/comments). */
export async function listClipComments(
  clipId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<CommentResponse>> {
  return apiJson<PaginatedResponse<CommentResponse>>(
    `/api/clips/${encodeURIComponent(clipId)}/comments?${paginationQuery(page, pageSize)}`,
  );
}

/** Create a comment on a clip (POST /api/clips/{clipId}/comments). */
export async function createComment(
  clipId: string,
  text: string,
  authUserId: string,
): Promise<CommentResponse> {
  return apiJson<CommentResponse>(`/api/clips/${encodeURIComponent(clipId)}/comments`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(authUserId),
    },
    body: JSON.stringify({ text }),
  });
}

/** Delete a comment owned by the authenticated user (DELETE /api/comments/{commentId}). */
export async function deleteComment(commentId: number, authUserId: string): Promise<void> {
  await apiFetch(`/api/comments/${encodeURIComponent(commentId)}`, {
    method: "DELETE",
    headers: authHeaders(authUserId),
  });
}

/** List paginated likes for a clip (GET /api/clips/{clipId}/likes). */
export async function listClipLikes(
  clipId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<LikeResponse>> {
  return apiJson<PaginatedResponse<LikeResponse>>(
    `/api/clips/${encodeURIComponent(clipId)}/likes?${paginationQuery(page, pageSize)}`,
  );
}

/** List paginated likes created by a user (GET /api/users/{userId}/likes). */
export async function listUserLikes(
  userId: string,
  page = 1,
  pageSize = 20,
): Promise<PaginatedResponse<LikeResponse>> {
  return apiJson<PaginatedResponse<LikeResponse>>(
    `/api/users/${encodeURIComponent(userId)}/likes?${paginationQuery(page, pageSize)}`,
  );
}

/**
 * Set the signed-in viewer's like on a clip (PUT ensures, DELETE ensures not).
 *
 * Both verbs are idempotent and return the committed state, so one retry after an
 * unknown outcome cannot double-count a like or surface a conflict.
 */
export async function setClipLike(
  clipId: string,
  liked: boolean,
  authUserId: string,
): Promise<ClipLikeState> {
  const path = `/api/clips/${encodeURIComponent(clipId)}/likes`;
  const init: RequestInit = { method: liked ? "PUT" : "DELETE", headers: authHeaders(authUserId) };
  try {
    return await apiJson<ClipLikeState>(path, init);
  } catch (err) {
    if (!(err instanceof OutcomeUnknownError)) throw err;
    return apiJson<ClipLikeState>(path, init);
  }
}

/** Import client-held (ephemeral) likes for the signed-in user (POST /api/likes/import). */
export async function importLikes(
  clipIds: readonly string[],
  authUserId: string,
): Promise<{ imported: number; skipped: number }> {
  return apiJson<{ imported: number; skipped: number }>("/api/likes/import", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(authUserId),
    },
    body: JSON.stringify({ clipIds: [...clipIds] }),
  });
}


// ---------------------------------------------------------------------------
// S-11 automatic transcription (docs/design/S-11-api-contract-proposal.md)
// ---------------------------------------------------------------------------

export type TranscriptionStatus = "pending" | "processing" | "completed" | "failed" | "disabled";

export interface TranscriptionResponse {
  clipId: string;
  status: TranscriptionStatus;
  text: string | null;
  noSpeech: boolean;
  language: string | null;
  languageProbability: number | null;
  model: string | null;
  error: { code: string; message: string } | null;
  attempts: number;
  updatedAt: string | null;
  completedAt: string | null;
}

/** Automatic transcription state of a clip (GET /api/clips/{clipId}/transcription). */
export async function getTranscription(
  clipId: string,
  authUserId?: number | null,
): Promise<TranscriptionResponse> {
  return apiJson<TranscriptionResponse>(`/api/clips/${encodeURIComponent(clipId)}/transcription`, {
    headers: authHeaders(authUserId),
  });
}

/** Retry a failed transcription, owner only (POST /api/clips/{clipId}/transcription). */
export async function requestTranscription(
  clipId: string,
  authUserId: number,
): Promise<TranscriptionResponse> {
  return apiJson<TranscriptionResponse>(`/api/clips/${encodeURIComponent(clipId)}/transcription`, {
    method: "POST",
    headers: authHeaders(authUserId),
  });
}
