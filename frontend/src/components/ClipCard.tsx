import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import {
  deleteClip,
  fetchAudioBlob,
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
  onSelectUser?: (userId: number) => void;
  onSelectTag?: (tag: string) => void;
  onDeleted?: (clipId: string) => void;
}

export const ClipCard: React.FC<ClipCardProps> = ({
  clip,
  onSelectUser,
  onSelectTag,
  onDeleted,
}) => {
  const { currentUser, usersById, followingIds, ensureUsersLoaded, toggleFollow } = useAuth();
  const { showSuccess, showError } = useAlerts();

  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioLoading, setAudioLoading] = useState(false);
  const [audioError, setAudioError] = useState<string | null>(null);

  const [likesTotal, setLikesTotal] = useState(0);
  const [likedByMe, setLikedByMe] = useState(false);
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

  const loadInteractions = useCallback(async () => {
    try {
      const [likesRes, commentsRes] = await Promise.all([
        listClipLikes(clip.id, 1, 100),
        listClipComments(clip.id, 1, 1),
      ]);
      setLikesTotal(likesRes.total);
      setLikesPreview(likesRes.items);
      setCommentsTotal(commentsRes.total);
      setLikedByMe(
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

  useEffect(() => {
    return () => {
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [audioUrl]);

  const handleLoadAndPlay = async () => {
    if (audioUrl) return;
    setAudioLoading(true);
    setAudioError(null);
    try {
      const blob = await fetchAudioBlob(clip.audioUrl);
      const url = URL.createObjectURL(blob);
      setAudioUrl(url);
    } catch (err) {
      const msg = formatApiError(err, "Could not load clip audio.");
      setAudioError(msg);
      showError(msg);
    } finally {
      setAudioLoading(false);
    }
  };

  const handleToggleLike = async () => {
    if (!currentUser) {
      showError("Sign in to like clips.");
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

      <div className="clip-meta-pills">
        <span>{formatDuration(clip.durationSeconds)}</span>
        <span>{clip.mimeType}</span>
        <span>{formatBytes(clip.byteSize)}</span>
        <span>{clip.fileName}</span>
      </div>

      <div className="clip-player-box">
        {!audioUrl ? (
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={audioLoading}
            onClick={handleLoadAndPlay}
          >
            {audioLoading ? "Loading audio…" : "Load & Play Audio"}
          </button>
        ) : (
          <audio controls autoPlay src={audioUrl} />
        )}
        {audioError && <p className="inline-error">{audioError}</p>}
      </div>

      <TranscriptionPanel clipId={clip.id} viewerId={currentUser?.id ?? null} isOwner={isOwner} />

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

      <div className="clip-interactions-bar">
        <button
          type="button"
          className={`btn btn-sm ${likedByMe ? "btn-liked" : "btn-secondary"}`}
          aria-pressed={likedByMe}
          disabled={busyAction}
          onClick={handleToggleLike}
        >
          {likedByMe ? "♥ Liked" : "♡ Like"} ({likesTotal})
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
          className="btn btn-secondary btn-sm"
          aria-expanded={showComments}
          onClick={() => setShowComments((prev) => !prev)}
        >
          💬 Comments ({commentsTotal})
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
