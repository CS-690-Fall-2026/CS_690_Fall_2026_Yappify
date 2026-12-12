import React, { useCallback, useEffect, useRef, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { useEphemeralLikes } from "../context/EphemeralLikesContext";
import {
  fetchAudioBlob,
  formatApiError,
  listClips,
  setClipLike,
  type ClipResponse,
} from "../data/api";
import { formatDuration } from "../utils/formatDuration";
import { extractTags } from "../utils/tags";
import { AudioVisualizerCanvas } from "./AudioVisualizerCanvas";
import { ClipComments } from "./ClipComments";
import { TranscriptionPanel } from "./TranscriptionPanel";

export interface SwipeFeedPlayerProps {
  onSelectUser?: (userId: string) => void;
  onSelectTag?: (tag: string) => void;
  onOpenUpload?: () => void;
}

const SWIPE_THRESHOLD_PX = 55;

export const SwipeFeedPlayer: React.FC<SwipeFeedPlayerProps> = ({
  onSelectUser,
  onSelectTag,
  onOpenUpload,
}) => {
  const { currentUser, usersById, followingIds, ensureUsersLoaded, toggleFollow } = useAuth();
  const ephemeralLikes = useEphemeralLikes();
  const { showSuccess, showError, showInfo } = useAlerts();

  const [clips, setClips] = useState<ClipResponse[]>([]);
  const [index, setIndex] = useState(0);
  const [nextPageToFetch, setNextPageToFetch] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const [audioEl, setAudioEl] = useState<HTMLAudioElement | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [audioLoading, setAudioLoading] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  const [commentsTotal, setCommentsTotal] = useState(0);
  const [likeBusy, setLikeBusy] = useState(false);
  const [showComments, setShowComments] = useState(false);
  const [transcriptOpen, setTranscriptOpen] = useState(false);

  const [dragOffsetX, setDragOffsetX] = useState(0);
  const dragStartXRef = useRef<number | null>(null);
  const dragOffsetXRef = useRef(0);

  const activeClip = clips[index] ?? null;
  const activeClipId = activeClip?.id ?? null;
  const activeClipAudioUrl = activeClip?.audioUrl ?? null;
  const activeClipDuration = activeClip?.durationSeconds ?? 0;

  const fetchClipsPage = useCallback(
    async (page: number, replace: boolean) => {
      if (replace) setLoading(true);
      try {
        const res = await listClips(page, 10);
        setClips((prev) => {
          if (replace) return res.items;
          const seen = new Set(prev.map((c) => c.id));
          return [...prev, ...res.items.filter((c) => !seen.has(c.id))];
        });
        setTotalPages(Math.max(1, res.totalPages));
        setNextPageToFetch(res.page + 1);
        await ensureUsersLoaded(res.items.map((c) => c.ownerId));
      } catch (err) {
        showError(formatApiError(err, "Failed to load swipe feed."));
      } finally {
        if (replace) setLoading(false);
      }
    },
    [ensureUsersLoaded, showError],
  );

  useEffect(() => {
    void fetchClipsPage(1, true);
  }, [fetchClipsPage]);

  // Pre-fetch next page when nearing the end of loaded clips.
  useEffect(() => {
    if (clips.length > 0 && index >= clips.length - 2 && nextPageToFetch <= totalPages) {
      void fetchClipsPage(nextPageToFetch, false);
    }
  }, [clips.length, fetchClipsPage, index, nextPageToFetch, totalPages]);

  // Load the audio blob when the clip identity changes — never when its interaction state does.
  // A like patches the clip object, and keying this on the object would stop playback, reset the
  // clock and re-download the audio on every like.
  useEffect(() => {
    let cancelled = false;
    let localUrl: string | null = null;

    setIsPlaying(false);
    setCurrentTime(0);
    setTranscriptOpen(false);
    setShowComments(false);

    if (!activeClipId || !activeClipAudioUrl) {
      setBlobUrl(null);
      setDuration(0);
      return;
    }

    setDuration(activeClipDuration);
    setAudioLoading(true);
    fetchAudioBlob(activeClipAudioUrl)
      .then((blob) => {
        if (cancelled) return;
        localUrl = URL.createObjectURL(blob);
        setBlobUrl(localUrl);
      })
      .catch((err) => {
        if (!cancelled) {
          setBlobUrl(null);
          showError(formatApiError(err, "Failed to load clip audio."));
        }
      })
      .finally(() => {
        if (!cancelled) setAudioLoading(false);
      });

    return () => {
      cancelled = true;
      if (localUrl) URL.revokeObjectURL(localUrl);
    };
  }, [activeClipId, activeClipAudioUrl, activeClipDuration, showError]);

  // The clip payload carries its own counts and the viewer's like state, so moving through the
  // deck costs no interaction requests. Likes are read from the clip itself (never a second
  // copy) and a mutation patches that entry, so swiping away and back cannot resurrect a
  // removed like.
  useEffect(() => {
    if (!activeClip) return;
    setCommentsTotal(activeClip.commentCount);
  }, [activeClip]);

  const goPrevious = useCallback(() => {
    setIndex((prev) => Math.max(0, prev - 1));
  }, []);

  const goNext = useCallback(() => {
    setIndex((prev) => Math.min(clips.length - 1, prev + 1));
  }, [clips.length]);

  const togglePlayPause = useCallback(async () => {
    const el = audioRef.current;
    if (!el || !blobUrl) return;
    if (el.paused) {
      try {
        await el.play();
      } catch {
        showError("Browser blocked playback. Tap Play again.");
      }
    } else {
      el.pause();
    }
  }, [blobUrl, showError]);

  const handleToggleLike = async () => {
    if (!activeClip || likeBusy) return;
    if (!currentUser) {
      const liked = ephemeralLikes.toggle(activeClip.id);
      showInfo(
        liked
          ? "Saved this like on this device. Sign in and it moves to your account."
          : "Removed the saved like.",
      );
      return;
    }
    setLikeBusy(true);
    try {
      const next = await setClipLike(activeClip.id, !shownLiked, currentUser.id);
      setClips((prev) =>
        prev.map((clip) =>
          clip.id === activeClip.id
            ? { ...clip, likeCount: next.likeCount, likedByMe: next.likedByMe }
            : clip,
        ),
      );
      showSuccess(next.likedByMe ? `Liked "${activeClip.title}".` : "Removed like.");
    } catch (err) {
      showError(formatApiError(err, "Could not update like."));
    } finally {
      setLikeBusy(false);
    }
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest("button, input, textarea, a")) return;
    dragStartXRef.current = e.clientX;
    dragOffsetXRef.current = 0;
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (dragStartXRef.current === null) return;
    const dx = e.clientX - dragStartXRef.current;
    dragOffsetXRef.current = dx;
    setDragOffsetX(dx);
  };

  const handlePointerUp = () => {
    if (dragStartXRef.current === null) return;
    const dx = dragOffsetXRef.current;
    if (dx <= -SWIPE_THRESHOLD_PX && index < clips.length - 1) {
      goNext();
    } else if (dx >= SWIPE_THRESHOLD_PX && index > 0) {
      goPrevious();
    }
    dragStartXRef.current = null;
    dragOffsetXRef.current = 0;
    setDragOffsetX(0);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (e.key === "ArrowRight") {
      e.preventDefault();
      goNext();
    } else if (e.key === "ArrowLeft") {
      e.preventDefault();
      goPrevious();
    }
  };

  if (loading) {
    return (
      <section className="panel" aria-label="Swipe feed">
        <p className="muted" role="status">
          Loading audio deck…
        </p>
      </section>
    );
  }

  if (!activeClip) {
    return (
      <section className="panel" aria-label="Swipe feed">
        <div className="empty-state">
          <p>No clips available in the swipe feed yet.</p>
          {onOpenUpload && (
            <button type="button" className="btn btn-primary" onClick={onOpenUpload}>
              Upload First Clip
            </button>
          )}
        </div>
      </section>
    );
  }

  const author = usersById[activeClip.ownerId];
  const isOwner = currentUser?.id === activeClip.ownerId;
  const isFollowing = followingIds.has(activeClip.ownerId);
  const tags = extractTags(activeClip.description);
  const ephemeralLiked = ephemeralLikes.isLiked(activeClip.id);
  const shownLiked = currentUser ? activeClip.likedByMe : ephemeralLiked;
  const shownLikesTotal = activeClip.likeCount + (!currentUser && ephemeralLiked ? 1 : 0);

  return (
    <section className="panel" aria-label="Swipe feed">
      <div className="panel-header">
        <p className="muted">
          Swipe left/right or use Skip controls · Clip {index + 1} of {clips.length}
        </p>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={() => void fetchClipsPage(1, true)}
        >
          Reload Deck
        </button>
      </div>

      <div
        className="swipe-deck-card"
        tabIndex={0}
        role="region"
        aria-label={`Swipeable player: ${activeClip.title}`}
        style={{ transform: dragOffsetX !== 0 ? `translateX(${dragOffsetX * 0.35}px)` : undefined }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={handlePointerUp}
        onKeyDown={handleKeyDown}
      >
        <div className="clip-card-header">
          <button
            type="button"
            className="author-pill"
            onClick={() => onSelectUser?.(activeClip.ownerId)}
          >
            <span className="avatar-circle" aria-hidden="true">
              {(author?.displayName ?? author?.username ?? "U").slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong>{author?.displayName ?? `User #${activeClip.ownerId}`}</strong>
              <small>@{author?.username ?? `user${activeClip.ownerId}`}</small>
            </span>
          </button>

          {!isOwner && currentUser && (
            <button
              type="button"
              className={`btn btn-sm ${isFollowing ? "btn-following" : "btn-secondary"}`}
              aria-pressed={isFollowing}
              onClick={() => void toggleFollow(activeClip.ownerId)}
            >
              {isFollowing ? "Following ✓" : "Follow"}
            </button>
          )}
        </div>

        <h3 className="swipe-clip-title">{activeClip.title}</h3>
        {activeClip.description && <p className="clip-description">{activeClip.description}</p>}

        {tags.length > 0 && (
          <div className="tag-row">
            {tags.map((tag) => (
              <button
                key={tag}
                type="button"
                className="tag-chip"
                onClick={() => onSelectTag?.(tag)}
              >
                #{tag}
              </button>
            ))}
          </div>
        )}

        <AudioVisualizerCanvas
          audioElement={audioEl}
          isPlaying={isPlaying}
          label={`Visualizer for ${activeClip.title}`}
        />

        <audio
          ref={(node) => {
            audioRef.current = node;
            setAudioEl(node);
          }}
          src={blobUrl ?? undefined}
          preload="metadata"
          onPlay={() => setIsPlaying(true)}
          onPause={() => setIsPlaying(false)}
          onEnded={() => {
            setIsPlaying(false);
            if (index < clips.length - 1) goNext();
          }}
          onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
          onLoadedMetadata={(e) => {
            if (Number.isFinite(e.currentTarget.duration) && e.currentTarget.duration > 0) {
              setDuration(e.currentTarget.duration);
            }
          }}
        />

        <div className="scrubber-row">
          <span>{formatDuration(currentTime)}</span>
          <input
            type="range"
            aria-label="Audio playback progress"
            min={0}
            max={duration > 0 ? duration : 1}
            step={0.1}
            value={Math.min(currentTime, duration > 0 ? duration : 1)}
            disabled={!blobUrl}
            onChange={(e) => {
              const next = Number(e.currentTarget.value);
              setCurrentTime(next);
              if (audioRef.current) audioRef.current.currentTime = next;
            }}
          />
          <span>{formatDuration(duration)}</span>
        </div>

        <div className="swipe-transport">
          <button
            type="button"
            className="btn btn-secondary"
            disabled={index <= 0}
            onClick={goPrevious}
          >
            ⏮ Previous
          </button>
          <button
            type="button"
            className="btn btn-primary btn-play-main"
            disabled={audioLoading || !blobUrl}
            onClick={() => void togglePlayPause()}
          >
            {audioLoading ? "Loading…" : isPlaying ? "⏸ Pause" : "▶ Play"}
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={index >= clips.length - 1}
            onClick={goNext}
          >
            Skip ⏭
          </button>
        </div>

        <TranscriptionPanel clipId={activeClip.id} viewerId={currentUser?.id ?? null} isOwner={isOwner} />

        <div className="clip-interactions-bar">
          <button
            type="button"
            className={`btn btn-sm ${shownLiked ? "btn-liked" : "btn-secondary"}`}
            aria-pressed={shownLiked}
            disabled={likeBusy}
            onClick={() => void handleToggleLike()}
          >
            {shownLiked ? "♥ Liked" : "♡ Like"} ({shownLikesTotal})
          </button>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            aria-expanded={showComments}
            onClick={() => setShowComments((prev) => !prev)}
          >
            💬 Comments ({commentsTotal})
          </button>
        </div>

        {activeClip.transcript && (
          <div className="transcript-box">
            <button
              type="button"
              className="transcript-toggle"
              aria-expanded={transcriptOpen}
              onClick={() => setTranscriptOpen((prev) => !prev)}
            >
              <span>Transcript</span>
              <span>{transcriptOpen ? "Hide ▲" : "Show ▼"}</span>
            </button>
            {transcriptOpen && <div className="transcript-content">{activeClip.transcript}</div>}
          </div>
        )}

        {showComments && (
          <ClipComments
            clipId={activeClip.id}
            onSelectUser={onSelectUser}
            onCountChange={setCommentsTotal}
          />
        )}
      </div>
    </section>
  );
};
