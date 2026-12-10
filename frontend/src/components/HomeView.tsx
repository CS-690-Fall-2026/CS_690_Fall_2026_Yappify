import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import {
  formatApiError,
  listClips,
  listUsers,
  type ClipResponse,
  type UserResponse,
} from "../data/api";
import { extractTags } from "../utils/tags";
import { ClipCard } from "./ClipCard";
import { GuestDemoClip } from "./GuestDemoClip";

export interface HomeViewProps {
  onOpenFeed: () => void;
  onOpenSwipeFeed: () => void;
  onOpenUpload: () => void;
  onOpenSearch: () => void;
  onOpenAccount: () => void;
  onSelectUser: (userId: number) => void;
  onSelectTag: (tag: string) => void;
}

export const HomeView: React.FC<HomeViewProps> = ({
  onOpenFeed,
  onOpenSwipeFeed,
  onOpenUpload,
  onOpenSearch,
  onOpenAccount,
  onSelectUser,
  onSelectTag,
}) => {
  const { currentUser, cacheUsers, ensureUsersLoaded } = useAuth();
  const { showError } = useAlerts();

  const [recentClips, setRecentClips] = useState<ClipResponse[]>([]);
  const [totalClips, setTotalClips] = useState(0);
  const [creators, setCreators] = useState<UserResponse[]>([]);
  const [loading, setLoading] = useState(true);

  const loadHome = useCallback(async () => {
    setLoading(true);
    try {
      const [clipsRes, usersRes] = await Promise.all([listClips(1, 6), listUsers(1, 12)]);
      setRecentClips(clipsRes.items);
      setTotalClips(clipsRes.total);
      setCreators(usersRes.items);
      cacheUsers(usersRes.items);
      await ensureUsersLoaded(clipsRes.items.map((c) => c.userId));
    } catch (err) {
      showError(formatApiError(err, "Failed to load home highlights."));
    } finally {
      setLoading(false);
    }
  }, [cacheUsers, ensureUsersLoaded, showError]);

  useEffect(() => {
    void loadHome();
  }, [loadHome]);

  const trendingTags = useMemo(() => {
    const counts = new Map<string, number>();
    for (const clip of recentClips) {
      for (const tag of extractTags(clip.description)) {
        counts.set(tag, (counts.get(tag) ?? 0) + 1);
      }
    }
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([tag]) => tag);
  }, [recentClips]);

  return (
    <div className="home-stack">
      <section className="hero-strip" aria-labelledby="home-hero-heading">
        <div className="hero-copy">
          <h2 id="home-hero-heading">
            {currentUser
              ? `Welcome back, ${currentUser.displayName}`
              : "Share 60-second audio moments"}
          </h2>
          <p className="muted">
            Record or upload short audio clips with descriptions, tags, and transcripts. Explore
            creators, swipe through the visualizer deck, and join the conversation.
          </p>
        </div>
        <div className="action-row">
          <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
            Record / Upload Clip
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenSwipeFeed}>
            Swipe Feed
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenFeed}>
            Browse Feed
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenSearch}>
            Search
          </button>
          {!currentUser && (
            <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenAccount}>
              Sign In / Join
            </button>
          )}
        </div>
      </section>

      {!currentUser && <GuestDemoClip />}

      <div className="home-grid">
        <section className="panel" aria-labelledby="home-recent-heading">
          <div className="panel-header">
            <div>
              <h2 id="home-recent-heading">Latest Clips ({totalClips})</h2>
              <p className="muted">Fresh audio from across Yappify.</p>
            </div>
            <div className="action-row">
              <button type="button" className="btn btn-secondary btn-sm" onClick={onOpenFeed}>
                View All
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={loading}
                onClick={() => void loadHome()}
              >
                Refresh
              </button>
            </div>
          </div>

          {loading ? (
            <p className="muted" role="status">
              Loading latest clips…
            </p>
          ) : recentClips.length === 0 ? (
            <div className="empty-state">
              <p>No clips have been published yet. Be the first to share one!</p>
              <button type="button" className="btn btn-primary btn-sm" onClick={onOpenUpload}>
                Upload or Record First Clip
              </button>
            </div>
          ) : (
            <div className="clip-list">
              {recentClips.map((clip) => (
                <ClipCard
                  key={clip.id}
                  clip={clip}
                  onSelectUser={onSelectUser}
                  onSelectTag={onSelectTag}
                  onDeleted={() => void loadHome()}
                />
              ))}
            </div>
          )}
        </section>

        <aside className="home-sidebar" aria-label="Community highlights">
          <section className="panel">
            <h3>Creators</h3>
            {creators.length === 0 ? (
              <p className="muted">No creators yet.</p>
            ) : (
              <ul className="follow-list">
                {creators.slice(0, 6).map((user) => (
                  <li key={user.id} className="follow-list-item">
                    <button
                      type="button"
                      className="link-btn"
                      onClick={() => onSelectUser(user.id)}
                    >
                      <strong>{user.displayName}</strong>{" "}
                      <span className="muted">@{user.username}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="panel">
            <h3>Trending Tags</h3>
            {trendingTags.length === 0 ? (
              <p className="muted">Add #tags to clip descriptions to see them here.</p>
            ) : (
              <div className="tag-row">
                {trendingTags.map((tag) => (
                  <button
                    key={tag}
                    type="button"
                    className="tag-chip"
                    onClick={() => onSelectTag(tag)}
                  >
                    #{tag}
                  </button>
                ))}
              </div>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
};
