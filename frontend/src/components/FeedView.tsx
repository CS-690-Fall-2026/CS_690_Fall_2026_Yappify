import React, { useCallback, useEffect, useRef, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { formatApiError, listClips, type ClipResponse } from "../data/api";
import { ClipCard } from "./ClipCard";
import { SwipeFeedPlayer } from "./SwipeFeedPlayer";

const PAGE_SIZE = 10;

export interface FeedViewProps {
  onSelectUser?: (userId: string) => void;
  onSelectTag?: (tag: string) => void;
  onOpenUpload?: () => void;
}

type FeedMode = "list" | "swipe";

export const FeedView: React.FC<FeedViewProps> = ({ onSelectUser, onSelectTag, onOpenUpload }) => {
  const { ensureUsersLoaded } = useAuth();
  const { showError } = useAlerts();

  const [mode, setMode] = useState<FeedMode>("list");
  const [clips, setClips] = useState<ClipResponse[]>([]);
  const [nextPage, setNextPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);

  const requestedPages = useRef<Set<number>>(new Set());
  const sentinelRef = useRef<HTMLDivElement | null>(null);

  const replace = nextPage === 1;
  const hasMore = totalPages > 0 && nextPage < totalPages;

  useEffect(() => {
    if (requestedPages.current.has(nextPage)) return;
    requestedPages.current.add(nextPage);

    if (replace) setLoading(true);
    else setLoadingMore(true);

    let cancelled = false;
    listClips(nextPage, PAGE_SIZE)
      .then(async (res) => {
        if (cancelled) return;
        setClips((prev) => (replace ? res.items : [...prev, ...res.items]));
        setTotalPages(res.totalPages);
        await ensureUsersLoaded(res.items.map((clip) => clip.ownerId));
      })
      .catch((err) => {
        if (cancelled) return;
        requestedPages.current.delete(nextPage);
        showError(formatApiError(err, "Failed to load clip feed."));
      })
      .finally(() => {
        if (cancelled) return;
        setLoading(false);
        setLoadingMore(false);
      });

    return () => {
      cancelled = true;
      // StrictMode mounts, cleans up, then mounts again. Leaving the page in the set made the
      // second run bail out while the cancelled first request ignored its own result, so `loading`
      // never cleared and the feed sat on "Loading clips…" whenever the response landed after the
      // cleanup. Dropping the marker lets the remount do the fetch.
      requestedPages.current.delete(nextPage);
    };
  }, [nextPage, refreshKey, replace, ensureUsersLoaded, showError]);

  // Infinite scroll: append the next page when the sentinel nears the viewport.
  useEffect(() => {
    const node = sentinelRef.current;
    if (!node || loading || loadingMore || !hasMore) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          setNextPage((page) => page + 1);
        }
      },
      { rootMargin: "240px 0px" },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [loading, loadingMore, hasMore, nextPage]);

  const refresh = useCallback(() => {
    requestedPages.current.clear();
    setClips([]);
    setTotalPages(0);
    setNextPage(1);
    setLoading(true);
    setRefreshKey((key) => key + 1);
  }, []);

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
              aria-selected={mode === "list"}
              className={`seg-btn ${mode === "list" ? "active" : ""}`}
              onClick={() => setMode("list")}
            >
              List
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === "swipe"}
              className={`seg-btn ${mode === "swipe" ? "active" : ""}`}
              onClick={() => setMode("swipe")}
            >
              Swipe
            </button>
          </div>
        </div>
      </div>

      {mode === "swipe" ? (
        <SwipeFeedPlayer
          onSelectUser={onSelectUser}
          onSelectTag={onSelectTag}
          onOpenUpload={onOpenUpload}
        />
      ) : (
        <section className="feed-list" aria-labelledby="feed-heading">
          {loading ? (
            <p className="muted" role="status">
              Loading clips…
            </p>
          ) : clips.length === 0 ? (
            <div className="empty-state">
              <p>No clips have been published yet.</p>
              {onOpenUpload && (
                <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
                  Upload a Clip
                </button>
              )}
            </div>
          ) : (
            <>
              <div className="clip-list">
                {clips.map((clip) => (
                  <ClipCard
                    key={clip.id}
                    clip={clip}
                    onSelectUser={onSelectUser}
                    onSelectTag={onSelectTag}
                    onDeleted={refresh}
                  />
                ))}
              </div>
              {loadingMore && (
                <p className="muted" role="status">
                  Loading more clips…
                </p>
              )}
              {hasMore ? (
                <div ref={sentinelRef} className="feed-sentinel" aria-hidden="true" />
              ) : (
                !loadingMore && <p className="muted feed-end">You have reached the end of the feed.</p>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
};
