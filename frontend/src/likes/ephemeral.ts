/**
 * Ephemeral likes: the likes a logged-out visitor leaves on clips.
 *
 * They never leave this browser. The reserved user id comes from
 * VITE_EPHEMERAL_USER_ID and defaults to the nil UUID, so it can never name a real
 * `users` row (ids are UUIDv7); the backend refuses to store a like for it (docs/backend-design.md
 * §11 (Ephemeral likes), INV-L1). A like is identified by (clipId, userId) and keeps exactly the
 * shape the server returns, `LikeResponse`.
 *
 * On sign-in the stored clips are imported for the real user and this store is
 * purged (see EphemeralLikesProvider).
 */

import type { LikeResponse } from "../data/api";

export const EPHEMERAL_LIKES_STORAGE_KEY = "yappify_ephemeral_likes_v1";

const DEFAULT_EPHEMERAL_USER_ID = "00000000-0000-0000-0000-000000000000";
const USER_ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

type ViteEnv = { readonly VITE_EPHEMERAL_USER_ID?: string };

function resolveEphemeralUserId(): string {
  // Read through a cast so the module compiles even where vite/client types are absent.
  const env = (import.meta as ImportMeta & { env?: ViteEnv }).env;
  const raw = env?.VITE_EPHEMERAL_USER_ID;
  if (raw === undefined || raw === "" || !USER_ID_RE.test(raw)) return DEFAULT_EPHEMERAL_USER_ID;
  return raw.toLowerCase();
}

/** Reserved user id for every ephemeral like; identical on all clients by default. */
export const EPHEMERAL_USER_ID = resolveEphemeralUserId();

function isEphemeralLike(value: unknown): value is LikeResponse {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Partial<LikeResponse>;
  return (
    typeof record.id === "number" &&
    Number.isInteger(record.id) &&
    record.id < 1 &&
    typeof record.userId === "string" &&
    record.userId === EPHEMERAL_USER_ID &&
    typeof record.clipId === "string" &&
    record.clipId.length > 0 &&
    typeof record.createdAt === "string"
  );
}

/** Read the stored ephemeral likes, dropping anything that is not one. */
export function readEphemeralLikes(): LikeResponse[] {
  try {
    const raw = localStorage.getItem(EPHEMERAL_LIKES_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(isEphemeralLike);
  } catch {
    return [];
  }
}

function writeEphemeralLikes(likes: readonly LikeResponse[]): LikeResponse[] {
  const next = [...likes];
  try {
    if (next.length === 0) {
      localStorage.removeItem(EPHEMERAL_LIKES_STORAGE_KEY);
    } else {
      localStorage.setItem(EPHEMERAL_LIKES_STORAGE_KEY, JSON.stringify(next));
    }
  } catch {
    // Storage quota / privacy mode: the in-memory copy still drives this session.
  }
  return next;
}

/** Add an ephemeral like for a clip, allocating the next negative synthetic id. */
export function addEphemeralLike(clipId: string, likes: readonly LikeResponse[]): LikeResponse[] {
  if (likes.some((like) => like.clipId === clipId)) return [...likes];
  const nextId = Math.min(0, ...likes.map((like) => like.id)) - 1;
  return writeEphemeralLikes([
    ...likes,
    {
      id: nextId,
      userId: EPHEMERAL_USER_ID,
      clipId,
      createdAt: new Date().toISOString(),
    },
  ]);
}

/** Remove the ephemeral like for a clip. */
export function removeEphemeralLike(clipId: string, likes: readonly LikeResponse[]): LikeResponse[] {
  return writeEphemeralLikes(likes.filter((like) => like.clipId !== clipId));
}

/** Purge every ephemeral like (after a successful import on sign-in). */
export function clearEphemeralLikes(): void {
  writeEphemeralLikes([]);
}
