import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { formatApiError, listClips, type ClipResponse } from "../data/api";
import { ClipCard } from "./ClipCard";
import { GuestDemoClip } from "./GuestDemoClip";
import { PaginationControls } from "./PaginationControls";
import { SwipeFeedPlayer } from "./SwipeFeedPlayer";

export interface FeedViewProps {
  onSelectUser?: (userId: number) => void;
  onSelectTag?: (tag: string) => void;
  onOpenUpload?: () => void;
}

type FeedFilter = "others" | "all" | "following";
type FeedViewMode = "list" | "swipe";

export const FeedView: React.FC<FeedViewProps> = ({ onSelectUser, onSelectTag, onOpenUpload }) => {
  const { currentUser, followingIds, ensureUsersLoaded } = useAuth();
  const { showError } = useAlerts();

  const [viewMode, setViewMode] = useState<FeedViewMode>("list");
  const [filter, setFilter] = useState<FeedFilter>(currentUser ? "others" : "all");
  const [clips, setClips] = useState<ClipResponse[]>([]);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(5);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!currentUser && filter !== "all") {
      setFilter("all");
      setPage(1);
    }
  }, [currentUser, filter]);

  const loadFeed = useCallback(
    async (targetPage: number, targetSize: number, activeFilter: FeedFilter) => {
      setLoading(true);
      try {
        if (activeFilter === "all") {
          const res = await listClips(targetPage, targetSize);
          setClips(res.items);
          setPage(res.page);
          setTotal(res.total);
          setTotalPages(res.totalPages);
          await ensureUsersLoaded(res.items.map((c) => c.userId));
        } else {
          // Fetch backend pages and filter cleanly for Others or Following.
          const collected: ClipResponse[] = [];
          let p = 1;
          let maxPages = 1;
          do {
            const res = await listClips(p, 100);
            collected.push(...res.items);
            maxPages = res.totalPages;
            p++;
          } while (p <= maxPages && p <= 10);

          const filtered = collected.filter((clip) => {
            if (activeFilter === "others") {
              return !currentUser || clip.userId !== currentUser.id;
            }
            return followingIds.has(clip.userId);
          });

          const nextTotal = filtered.length;
          const nextTotalPages = nextTotal > 0 ? Math.ceil(nextTotal / targetSize) : 0;
          const safePage = nextTotalPages > 0 ? Math.min(targetPage, nextTotalPages) : 1;
          const start = (safePage - 1) * targetSize;
          const pageItems = filtered.slice(start, start + targetSize);

          setClips(pageItems);
          setPage(safePage);
          setTotal(nextTotal);
          setTotalPages(nextTotalPages);
          await ensureUsersLoaded(pageItems.map((c) => c.userId));
        }
      } catch (err) {
        showError(formatApiError(err, "Failed to load clip feed."));
      } finally {
        setLoading(false);
      }
    },
    [currentUser, ensureUsersLoaded, followingIds, showError],
  );

  useEffect(() => {
    void loadFeed(page, pageSize, filter);
  }, [filter, loadFeed, page, pageSize]);

  return (
    <div className="feed-stack">
      <div className="panel-header">
        <div>
          <h2 id="feed-heading">Feed</h2>
          <p className="muted">Listen, like, comment, and follow creators across Yappify.</p>
        </div>
        <div className="action-row">
          <div className="segmented-control" role="tablist" aria-label="Feed view">
            <button
              type="button"
              role="tab"
              aria-selected={viewMode === "list"}
              className={`seg-btn ${viewMode === "list" ? "active" : ""}`}
              onClick={() => setViewMode("list")}
            >
              List
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={viewMode === "swipe"}
              className={`seg-btn ${viewMode === "swipe" ? "active" : ""}`}
              onClick={() => setViewMode("swipe")}
            >
              Swipe
            </button>
          </div>
          {viewMode === "list" && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              disabled={loading}
              onClick={() => void loadFeed(page, pageSize, filter)}
            >
              Refresh
            </button>
          )}
        </div>
      </div>

      {!currentUser && <GuestDemoClip />}

      {viewMode === "swipe" ? (
        <SwipeFeedPlayer
          onSelectUser={onSelectUser}
          onSelectTag={onSelectTag}
          onOpenUpload={onOpenUpload}
        />
      ) : (
        <section className="panel" aria-label="Clip list">
          <div className="segmented-control" role="tablist" aria-label="Feed filter">
            {currentUser && (
              <button
                type="button"
                role="tab"
                aria-selected={filter === "others"}
                className={`seg-btn ${filter === "others" ? "active" : ""}`}
                onClick={() => {
                  setFilter("others");
                  setPage(1);
                }}
              >
                From Other Users
              </button>
            )}
            <button
              type="button"
              role="tab"
              aria-selected={filter === "all"}
              className={`seg-btn ${filter === "all" ? "active" : ""}`}
              onClick={() => {
                setFilter("all");
                setPage(1);
              }}
            >
              All Clips
            </button>
            {currentUser && (
              <button
                type="button"
                role="tab"
                aria-selected={filter === "following"}
                className={`seg-btn ${filter === "following" ? "active" : ""}`}
                onClick={() => {
                  setFilter("following");
                  setPage(1);
                }}
              >
                Following
              </button>
            )}
          </div>

          {loading ? (
            <p className="muted" role="status">
              Loading clips…
            </p>
          ) : clips.length === 0 ? (
            <div className="empty-state">
              <p>
                {filter === "following"
                  ? "No clips from creators you follow yet."
                  : filter === "others"
                    ? "No clips from other users yet."
                    : "No published clips yet."}
              </p>
              {onOpenUpload && (
                <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
                  Upload a Clip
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
                  onDeleted={() => void loadFeed(page, pageSize, filter)}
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
      )}
    </div>
  );
};
