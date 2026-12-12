import React, { useEffect, useRef, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { useEphemeralLikes } from "../context/EphemeralLikesContext";
import {
  deleteClip,
  formatApiError,
  getClip,
  likeClip,
  listClipLikes,
  unlikeClip,
  type ClipResponse,
  type LikeResponse,
} from "../data/api";
import { formatDuration } from "../utils/formatDuration";
import { extractTags, formatBytes, formatDateTime } from "../utils/tags";
import { ClipComments } from "./ClipComments";
import { TranscriptionPanel } from "./TranscriptionPanel";

export interface ClipCardProps {
  clip: ClipResponse;
  onSelectUser?: (userId: string) => void;
  onSelectTag?: (tag: string) => void;
  onDeleted?: (clipId: string) => void;
}

const HeartIcon: React.FC<{ filled: boolean }> = ({ filled }) => (
  <svg
    className="icon"
    viewBox="0 0 24 24"
    width="18"
    height="18"
    aria-hidden="true"
    focusable="false"
    fill={filled ? "currentColor" : "none"}
    stroke="currentColor"
    strokeWidth={filled ? 0 : 2}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M20.8 5.6a5.1 5.1 0 0 0-7.2 0L12 7.2l-1.6-1.6a5.1 5.1 0 1 0-7.2 7.2l1.6 1.6L12 21.4l7.2-7.2 1.6-1.6a5.1 5.1 0 0 0 0-7.2z" />
  </svg>
);

const CommentIcon: React.FC = () => (
  <svg
    className="icon"
    viewBox="0 0 24 24"
    width="18"
    height="18"
    aria-hidden="true"
    focusable="false"
    fill="none"
    stroke="currentColor"
    strokeWidth={2}
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9.6 9.6 0 0 1-3.4-.6L3 21l1.7-4.2a8.1 8.1 0 0 1-1.2-4.3 8.4 8.4 0 0 1 9-8.4 8.4 8.4 0 0 1 8.5 8.4z" />
  </svg>
);

export const ClipCard: React.FC<ClipCardProps> = ({
  clip,
  onSelectUser,
  onSelectTag,
  onDeleted,
}) => {
  const { currentUser, usersById, followingIds, ensureUsersLoaded, toggleFollow } = useAuth();
  const ephemeralLikes = useEphemeralLikes();
  const { showSuccess, showError, showInfo } = useAlerts();

  const [audioFailed, setAudioFailed] = useState(false);
  const [likeState, setLikeState] = useState({ count: clip.likeCount, liked: clip.likedByMe });
  const [likesPreview, setLikesPreview] = useState<LikeResponse[]>([]);
  const [showLikers, setShowLikers] = useState(false);
  const [commentsTotal, setCommentsTotal] = useState(clip.commentCount);
  const [showComments, setShowComments] = useState(false);
  const [transcriptOpen, setTranscriptOpen] = useState(false);
  const [busyAction, setBusyAction] = useState(false);

  const author = usersById[clip.ownerId];
  const isOwner = currentUser?.id === clip.ownerId;
  const isFollowing = followingIds.has(clip.ownerId);
  const tags = extractTags(clip.description);

  const ephemeralLiked = ephemeralLikes.isLiked(clip.id);
  const likedByMe = currentUser ? likeState.liked : ephemeralLiked;
  const likesTotal = likeState.count + (!currentUser && ephemeralLiked ? 1 : 0);

  // Counts and viewer flags ship with the clip, so mounting a feed page costs no per-card
  // requests. Only the liker preview is fetched, and only when its panel is opened.
  useEffect(() => {
    void ensureUsersLoaded([clip.ownerId]);
  }, [clip.ownerId, ensureUsersLoaded]);

  useEffect(() => {
    setLikeState({ count: clip.likeCount, liked: clip.likedByMe });
    setCommentsTotal(clip.commentCount);
  }, [clip.id, clip.likeCount, clip.commentCount, clip.likedByMe]);

  // Signing in changes who is asking, so re-derive my like state from the server once per card
  // instead of inferring it from the first page of likes (wrong past 100).
  const knownViewer = useRef<string | null>(currentUser?.id ?? null);
  useEffect(() => {
    const viewerId = currentUser?.id ?? null;
    if (knownViewer.current === viewerId) return;
    knownViewer.current = viewerId;
    if (viewerId === null) return;
    let cancelled = false;
    getClip(clip.id)
      .then((fresh) => {
        if (cancelled) return;
        setLikeState({ count: fresh.likeCount, liked: fresh.likedByMe });
        setCommentsTotal(fresh.commentCount);
      })
      .catch(() => {
        // Non-fatal: the payload values still render.
      });
    return () => {
      cancelled = true;
    };
  }, [clip.id, currentUser?.id]);

  useEffect(() => {
    if (!showLikers) return;
    let cancelled = false;
    listClipLikes(clip.id, 1, 100)
      .then(async (res) => {
        if (cancelled) return;
        setLikesPreview(res.items);
        await ensureUsersLoaded(res.items.slice(0, 10).map((like) => like.userId));
      })
      .catch(() => {
        // The preview is optional; the count still renders.
      });
    return () => {
      cancelled = true;
    };
  }, [showLikers, clip.id, ensureUsersLoaded]);

  const handleToggleLike = async () => {
    if (!currentUser) {
      const liked = ephemeralLikes.toggle(clip.id);
      showInfo(
        liked
          ? `Saved this like on this device. Sign in and it moves to your account.`
          : "Removed the saved like.",
      );
      return;
    }
    setBusyAction(true);
    try {
      if (likedByMe) {
        await unlikeClip(clip.id, currentUser.id);
        showSuccess("Removed like.");
        setLikeState((prev) => ({ count: Math.max(0, prev.count - 1), liked: false }));
      } else {
        await likeClip(clip.id, currentUser.id);
        showSuccess(`Liked "${clip.title}".`);
        setLikeState((prev) => ({ count: prev.count + 1, liked: true }));
      }
    } catch (err) {
      showError(formatApiError(err, "Could not update like."));
    } finally {
      setBusyAction(false);
    }
  };

  const handleDeleteClip = async () => {
    if (!currentUser || !isOwner) return;
    setBusyAction(true);
    try {
      await deleteClip(clip.id, currentUser.id);
      showSuccess(`Deleted "${clip.title}".`);
      onDeleted?.(clip.id);
    } catch (err) {
      showError(formatApiError(err, "Could not delete clip."));
    } finally {
      setBusyAction(false);
    }
  };

  return (
    <article className="clip-card">
      <div className="clip-card-header">
        <div className="clip-author-block">
          <button
            type="button"
            className="author-pill"
            onClick={() => onSelectUser?.(clip.ownerId)}
          >
            <span className="avatar-circle" aria-hidden="true">
              {(author?.displayName ?? author?.username ?? "U").slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong data-slot="author-name">
                {author?.displayName ?? `User #${clip.ownerId}`}
              </strong>
              <small data-slot="author-handle">@{author?.username ?? `user${clip.ownerId}`}</small>
            </span>
          </button>
          <span className="clip-time muted" data-slot="timestamp">
            {formatDateTime(clip.createdAt)}
          </span>
        </div>

        <div className="clip-header-actions">
          {!isOwner && currentUser && (
            <button
              type="button"
              className={`btn btn-sm ${isFollowing ? "btn-following" : "btn-secondary"}`}
              aria-pressed={isFollowing}
              onClick={() => void toggleFollow(clip.ownerId)}
            >
              {isFollowing ? "Following ✓" : "Follow"}
            </button>
          )}
          {isOwner && (
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={busyAction}
              onClick={handleDeleteClip}
            >
              Delete
            </button>
          )}
        </div>
      </div>

      <h3 className="clip-title" data-slot="title">
        {clip.title}
      </h3>
      {clip.description && (
        <p className="clip-description" data-slot="description">
          {clip.description}
        </p>
      )}

      {tags.length > 0 && (
        <div className="tag-row">
          {tags.map((tag) => (
            <button
              key={tag}
              type="button"
              className="tag-chip"
              data-slot="tag"
              onClick={() => onSelectTag?.(tag)}
            >
              #{tag}
            </button>
          ))}
        </div>
      )}

      <div className="clip-player-box">
        {audioFailed ? (
          <p className="inline-error" role="alert">
            The audio for this clip could not be loaded.
          </p>
        ) : (
          <audio
            controls
            preload="metadata"
            src={clip.audioUrl}
            onError={() => setAudioFailed(true)}
          />
        )}
        <div className="clip-meta-pills">
          <span data-slot="duration">{formatDuration(clip.durationSeconds)}</span>
          <span data-slot="mime">{clip.mimeType}</span>
          <span data-slot="size">{formatBytes(clip.byteSize)}</span>
        </div>
      </div>

      <TranscriptionPanel clipId={clip.id} viewerId={currentUser?.id ?? null} isOwner={isOwner} />

      <div className="clip-interactions-bar">
        <button
          type="button"
          className={`like-btn ${likedByMe ? "like-btn-active" : ""}`}
          aria-pressed={likedByMe}
          aria-label={`${likedByMe ? "Liked" : "Like"} (${likesTotal} ${
            likesTotal === 1 ? "like" : "likes"
          }) for ${clip.title}`}
          disabled={busyAction}
          data-slot="like"
          onClick={() => void handleToggleLike()}
        >
          <HeartIcon filled={likedByMe} />
          <span>{likedByMe ? "Liked" : "Like"}</span>
          <span className="like-count" data-testid="like-count">
            {likesTotal}
          </span>
        </button>

        {likesTotal > 0 && (
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            data-slot="view-likes"
            aria-expanded={showLikers}
            onClick={() => setShowLikers((prev) => !prev)}
          >
            {showLikers ? "Hide likes" : "View likes"}
          </button>
        )}

        <button
          type="button"
          className="btn btn-secondary btn-sm btn-with-icon"
          data-slot="comments"
          aria-expanded={showComments}
          onClick={() => setShowComments((prev) => !prev)}
        >
          <CommentIcon />
          <span>Comments ({commentsTotal})</span>
        </button>
      </div>

      {showLikers && (
        <div className="likers-panel">
          <strong>Liked by:</strong>{" "}
          {likesPreview.map((like, idx) => {
            const u = usersById[like.userId];
            return (
              <React.Fragment key={like.id}>
                {idx > 0 && ", "}
                <button
                  type="button"
                  className="link-btn"
                  onClick={() => onSelectUser?.(like.userId)}
                >
                  {u ? `@${u.username}` : `User #${like.userId}`}
                </button>
              </React.Fragment>
            );
          })}
          {likesTotal > likesPreview.length && (
            <span className="muted"> and {likesTotal - likesPreview.length} more</span>
          )}
        </div>
      )}

      {clip.transcript && (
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
          {transcriptOpen && <div className="transcript-content">{clip.transcript}</div>}
        </div>
      )}

      {showComments && (
        <ClipComments
          clipId={clip.id}
          onSelectUser={onSelectUser}
          onCountChange={setCommentsTotal}
        />
      )}
    </article>
  );
};
