import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import {
  createComment,
  deleteComment,
  formatApiError,
  listClipComments,
  type CommentResponse,
} from "../data/api";
import { formatDateTime } from "../utils/tags";
import { PaginationControls } from "./PaginationControls";

export interface ClipCommentsProps {
  clipId: string;
  onSelectUser?: (userId: string) => void;
  onCountChange?: (total: number) => void;
}

export const ClipComments: React.FC<ClipCommentsProps> = ({
  clipId,
  onSelectUser,
  onCountChange,
}) => {
  const { currentUser, usersById, ensureUsersLoaded } = useAuth();
  const { showSuccess, showError } = useAlerts();

  const [comments, setComments] = useState<CommentResponse[]>([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [text, setText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadComments = useCallback(
    async (targetPage: number) => {
      setLoading(true);
      try {
        const res = await listClipComments(clipId, targetPage, 5);
        setComments(res.items);
        setPage(res.page);
        setTotalPages(res.totalPages);
        setTotal(res.total);
        onCountChange?.(res.total);
        await ensureUsersLoaded(res.items.map((c) => c.userId));
      } catch (err) {
        showError(formatApiError(err, "Failed to load comments."));
      } finally {
        setLoading(false);
      }
    },
    [clipId, ensureUsersLoaded, onCountChange, showError],
  );

  useEffect(() => {
    void loadComments(1);
  }, [loadComments]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentUser) {
      showError("Sign in to add a comment.");
      return;
    }
    const clean = text.trim();
    if (!clean) {
      showError("Comment text cannot be blank.");
      return;
    }
    setSubmitting(true);
    try {
      await createComment(clipId, clean, currentUser.id);
      setText("");
      showSuccess("Comment added.");
      await loadComments(1);
    } catch (err) {
      showError(formatApiError(err, "Could not post comment."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (commentId: number) => {
    if (!currentUser) return;
    setSubmitting(true);
    try {
      await deleteComment(commentId, currentUser.id);
      showSuccess("Comment deleted.");
      const nextPage = comments.length === 1 && page > 1 ? page - 1 : page;
      await loadComments(nextPage);
    } catch (err) {
      showError(formatApiError(err, "Could not delete comment."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="comments-box">
      <form className="comment-form" onSubmit={handleAdd}>
        <input
          type="text"
          maxLength={1000}
          placeholder={currentUser ? "Write a comment…" : "Sign in to comment…"}
          value={text}
          disabled={submitting || !currentUser}
          aria-label="Add a comment"
          onChange={(e) => setText(e.currentTarget.value)}
        />
        <button
          type="submit"
          className="btn btn-primary btn-sm"
          disabled={submitting || !currentUser || !text.trim()}
        >
          Post
        </button>
      </form>

      {loading ? (
        <p className="muted">Loading comments…</p>
      ) : comments.length === 0 ? (
        <p className="muted">No comments yet. Start the conversation!</p>
      ) : (
        <ul className="comment-list">
          {comments.map((comment) => {
            const author = usersById[comment.userId];
            const isOwner = currentUser?.id === comment.userId;
            return (
              <li key={comment.id} className="comment-item">
                <div className="comment-meta">
                  <button
                    type="button"
                    className="link-btn"
                    onClick={() => onSelectUser?.(comment.userId)}
                  >
                    {author ? `@${author.username}` : `User #${comment.userId}`}
                  </button>
                  <span className="muted">{formatDateTime(comment.createdAt)}</span>
                </div>
                <p className="comment-text">{comment.text}</p>
                {isOwner && (
                  <button
                    type="button"
                    className="btn btn-ghost btn-xs"
                    disabled={submitting}
                    onClick={() => handleDelete(comment.id)}
                  >
                    Delete comment
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {totalPages > 1 && (
        <PaginationControls
          page={page}
          totalPages={totalPages}
          total={total}
          onPageChange={(p) => void loadComments(p)}
          disabled={loading}
        />
      )}
    </div>
  );
};
