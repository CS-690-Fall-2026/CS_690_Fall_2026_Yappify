import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { useEphemeralLikes } from "../context/EphemeralLikesContext";
import {
  deleteClip,
  formatApiError,
  likeClip,
  listClipComments,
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
  const [serverLikesTotal, setServerLikesTotal] = useState(0);
  const [serverLikedByMe, setServerLikedByMe] = useState(false);
  const [likesPreview, setLikesPreview] = useState<LikeResponse[]>([]);
  const [showLikers, setShowLikers] = useState(false);
  const [commentsTotal, setCommentsTotal] = useState(0);
  const [showComments, setShowComments] = useState(false);
  const [transcriptOpen, setTranscriptOpen] = useState(false);
  const [busyAction, setBusyAction] = useState(false);

  const author = usersById[clip.userId];
  const isOwner = currentUser?.id === clip.userId;
  const isFollowing = followingIds.has(clip.userId);
  const tags = extractTags(clip.description);

  const ephemeralLiked = ephemeralLikes.isLiked(clip.id);
  const likedByMe = currentUser ? serverLikedByMe : ephemeralLiked;
  const likesTotal = serverLikesTotal + (!currentUser && ephemeralLiked ? 1 : 0);

  const loadInteractions = useCallback(async () => {
    try {
      const [likesRes, commentsRes] = await Promise.all([
        listClipLikes(clip.id, 1, 100),
        listClipComments(clip.id, 1, 1),
      ]);
      setServerLikesTotal(likesRes.total);
      setLikesPreview(likesRes.items);
      setCommentsTotal(commentsRes.total);
      setServerLikedByMe(
        currentUser ? likesRes.items.some((like) => like.userId === currentUser.id) : false,
      );
      await ensureUsersLoaded([
        clip.userId,
        ...likesRes.items.slice(0, 10).map((like) => like.userId),
      ]);
    } catch {
      // Non-fatal: metadata still renders.
    }
  }, [clip.id, clip.userId, currentUser, ensureUsersLoaded]);

  useEffect(() => {
    void loadInteractions();
  }, [loadInteractions]);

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
      } else {
        await likeClip(clip.id, currentUser.id);
        showSuccess(`Liked "${clip.title}".`);
      }
      await loadInteractions();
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
            onClick={() => onSelectUser?.(clip.userId)}
          >
            <span className="avatar-circle" aria-hidden="true">
              {(author?.displayName ?? author?.username ?? "U").slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong>{author?.displayName ?? `User #${clip.userId}`}</strong>
              <small>@{author?.username ?? `user${clip.userId}`}</small>
            </span>
          </button>
          <span className="clip-time muted">{formatDateTime(clip.createdAt)}</span>
        </div>

        <div className="clip-header-actions">
          {!isOwner && currentUser && (
            <button
              type="button"
              className={`btn btn-sm ${isFollowing ? "btn-following" : "btn-secondary"}`}
              aria-pressed={isFollowing}
              onClick={() => void toggleFollow(clip.userId)}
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

      <h3 className="clip-title">{clip.title}</h3>
      {clip.description && <p className="clip-description">{clip.description}</p>}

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
          <span>{formatDuration(clip.durationSeconds)}</span>
          <span>{clip.mimeType}</span>
          <span>{formatBytes(clip.byteSize)}</span>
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
            aria-expanded={showLikers}
            onClick={() => setShowLikers((prev) => !prev)}
          >
            {showLikers ? "Hide likes" : "View likes"}
          </button>
        )}

        <button
          type="button"
          className="btn btn-secondary btn-sm btn-with-icon"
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
