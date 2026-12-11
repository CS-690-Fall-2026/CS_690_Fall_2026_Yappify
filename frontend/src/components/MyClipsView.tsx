import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { formatApiError, listUserClips, type ClipResponse } from "../data/api";
import { ClipCard } from "./ClipCard";
import { PaginationControls } from "./PaginationControls";

export interface MyClipsViewProps {
  onOpenUpload?: () => void;
  onRequireAuth?: () => void;
  onSelectUser?: (userId: string) => void;
  onSelectTag?: (tag: string) => void;
}

export const MyClipsView: React.FC<MyClipsViewProps> = ({
  onOpenUpload,
  onRequireAuth,
  onSelectUser,
  onSelectTag,
}) => {
  const { currentUser } = useAuth();
  const { showError } = useAlerts();

  const [clips, setClips] = useState<ClipResponse[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(5);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(false);

  const loadMyClips = useCallback(
    async (targetPage: number, targetSize: number) => {
      if (!currentUser) return;
      setLoading(true);
      try {
        const res = await listUserClips(currentUser.id, targetPage, targetSize);
        setClips(res.items);
        setPage(res.page);
        setTotal(res.total);
        setTotalPages(res.totalPages);
      } catch (err) {
        showError(formatApiError(err, "Failed to load your clips."));
      } finally {
        setLoading(false);
      }
    },
    [currentUser, showError],
  );

  useEffect(() => {
    if (currentUser) {
      void loadMyClips(page, pageSize);
    } else {
      setClips([]);
      setTotal(0);
      setTotalPages(0);
    }
  }, [currentUser, loadMyClips, page, pageSize]);

  if (!currentUser) {
    return (
      <section className="panel" aria-labelledby="my-clips-heading">
        <h2 id="my-clips-heading">My Uploaded Clips</h2>
        <div className="empty-state">
          <p>Sign in or create an account to view and manage your uploaded clips.</p>
          <button type="button" className="btn btn-primary" onClick={onRequireAuth}>
            Sign In / Register
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="panel" aria-labelledby="my-clips-heading">
      <div className="panel-header">
        <div>
          <h2 id="my-clips-heading">My Uploaded Clips</h2>
          <p className="muted">
            Clips published by <strong>@{currentUser.username}</strong>
          </p>
        </div>
        <div className="action-row">
          {onOpenUpload && (
            <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
              + Upload Clip
            </button>
          )}
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={loading}
            onClick={() => void loadMyClips(page, pageSize)}
          >
            Refresh
          </button>
        </div>
      </div>

      {loading ? (
        <p className="muted" role="status">
          Loading your clips…
        </p>
      ) : clips.length === 0 ? (
        <div className="empty-state">
          <p>You haven't uploaded any clips yet.</p>
          {onOpenUpload && (
            <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
              Upload your first clip
            </button>
          )}
        </div>
      ) : (
        <div className="clip-list">
          {clips.map((clip) => (
            <ClipCard
              key={clip.id}
              clip={clip}
              onSelectUser={onSelectUser}
              onSelectTag={onSelectTag}
              onDeleted={() => {
                const nextPage = clips.length === 1 && page > 1 ? page - 1 : page;
                setPage(nextPage);
                void loadMyClips(nextPage, pageSize);
              }}
            />
          ))}
        </div>
      )}

      {total > 0 && (
        <PaginationControls
          page={page}
          totalPages={totalPages}
          total={total}
          pageSize={pageSize}
          disabled={loading}
          onPageChange={(next) => setPage(next)}
          onPageSizeChange={(nextSize) => {
            setPageSize(nextSize);
            setPage(1);
          }}
        />
      )}
    </section>
  );
};
