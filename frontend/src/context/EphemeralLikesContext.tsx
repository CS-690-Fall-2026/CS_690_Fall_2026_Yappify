/**
 * Ephemeral likes provider.
 *
 * Owns the browser-local likes a logged-out visitor leaves, and converts them to
 * the signed-in account the moment a user appears: one bulk import, then the
 * local records are purged. A failed import keeps the records so nothing is lost
 * silently (docs/backend-design.md §11 (Ephemeral likes)).
 */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { formatApiError, importLikes, type LikeResponse } from "../data/api";
import {
  addEphemeralLike,
  clearEphemeralLikes,
  EPHEMERAL_USER_ID,
  readEphemeralLikes,
  removeEphemeralLike,
} from "../likes/ephemeral";
import { useAlerts } from "./AlertContext";
import { useAuth } from "./AuthContext";

interface EphemeralLikesContextValue {
  likes: readonly LikeResponse[];
  ephemeralUserId: number;
  isLiked: (clipId: string) => boolean;
  /** Toggle the ephemeral like for a clip; returns the new liked state. */
  toggle: (clipId: string) => boolean;
  clear: () => void;
}

const EphemeralLikesContext = createContext<EphemeralLikesContextValue | null>(null);

export const EphemeralLikesProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { currentUser } = useAuth();
  const { showSuccess, showError } = useAlerts();
  const [likes, setLikes] = useState<LikeResponse[]>(() => readEphemeralLikes());
  const convertedFor = useRef<number | null>(null);

  const toggle = useCallback((clipId: string): boolean => {
    const stored = readEphemeralLikes();
    const wasLiked = stored.some((like) => like.clipId === clipId);
    const next = wasLiked ? removeEphemeralLike(clipId, stored) : addEphemeralLike(clipId, stored);
    setLikes(next);
    return !wasLiked;
  }, []);

  const clear = useCallback(() => {
    clearEphemeralLikes();
    setLikes([]);
  }, []);

  // Convert on sign-in: import every stored clip for the real user, then purge.
  useEffect(() => {
    const userId = currentUser?.id;
    if (userId === undefined) return;
    const pending = readEphemeralLikes();
    if (pending.length === 0) {
      if (likes.length > 0) setLikes([]);
      return;
    }
    if (convertedFor.current === userId) return;
    convertedFor.current = userId;

    let cancelled = false;
    importLikes(
      pending.map((like) => like.clipId),
      userId,
    )
      .then((result) => {
        if (cancelled) return;
        clearEphemeralLikes();
        setLikes([]);
        if (result.imported > 0) {
          showSuccess(
            `Moved ${result.imported} saved like${result.imported === 1 ? "" : "s"} to your account.`,
          );
        }
      })
      .catch((err) => {
        if (cancelled) return;
        // Keep the records so a later sign-in can retry; never drop a like silently.
        convertedFor.current = null;
        showError(formatApiError(err, "Could not move your saved likes to your account."));
      });

    return () => {
      cancelled = true;
    };
  }, [currentUser, likes.length, showError, showSuccess]);

  const value = useMemo<EphemeralLikesContextValue>(
    () => ({
      likes,
      ephemeralUserId: EPHEMERAL_USER_ID,
      isLiked: (clipId: string) => likes.some((like) => like.clipId === clipId),
      toggle,
      clear,
    }),
    [likes, toggle, clear],
  );

  return <EphemeralLikesContext.Provider value={value}>{children}</EphemeralLikesContext.Provider>;
};

export function useEphemeralLikes(): EphemeralLikesContextValue {
  const ctx = useContext(EphemeralLikesContext);
  if (!ctx) {
    throw new Error("useEphemeralLikes must be used within an EphemeralLikesProvider");
  }
  return ctx;
}
