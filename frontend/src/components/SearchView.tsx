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

export interface SearchViewProps {
  initialQuery?: string;
  onSelectUser: (userId: string) => void;
}

type SearchScope = "all" | "clips" | "users";

export const SearchView: React.FC<SearchViewProps> = ({ initialQuery = "", onSelectUser }) => {
  const { currentUser, followingIds, cacheUsers, toggleFollow } = useAuth();
  const { showError } = useAlerts();

  const [query, setQuery] = useState(initialQuery);
  const [scope, setScope] = useState<SearchScope>("all");
  const [allUsers, setAllUsers] = useState<UserResponse[]>([]);
  const [allClips, setAllClips] = useState<ClipResponse[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (initialQuery) setQuery(initialQuery);
  }, [initialQuery]);

  const loadDirectory = useCallback(async () => {
    setLoading(true);
    try {
      const usersAcc: UserResponse[] = [];
      let uPage = 1;
      let uTotalPages = 1;
      do {
        const res = await listUsers(uPage, 100);
        usersAcc.push(...res.items);
        uTotalPages = res.totalPages;
        uPage++;
      } while (uPage <= uTotalPages && uPage <= 10);

      const clipsAcc: ClipResponse[] = [];
      let cPage = 1;
      let cTotalPages = 1;
      do {
        const res = await listClips(cPage, 100);
        clipsAcc.push(...res.items);
        cTotalPages = res.totalPages;
        cPage++;
      } while (cPage <= cTotalPages && cPage <= 10);

      setAllUsers(usersAcc);
      setAllClips(clipsAcc);
      cacheUsers(usersAcc);
    } catch (err) {
      showError(formatApiError(err, "Could not load search index."));
    } finally {
      setLoading(false);
    }
  }, [cacheUsers, showError]);

  useEffect(() => {
    void loadDirectory();
  }, [loadDirectory]);

  const usersMap = useMemo(() => {
    const map = new Map<number, UserResponse>();
    for (const u of allUsers) map.set(u.id, u);
    return map;
  }, [allUsers]);

  const availableTags = useMemo(() => {
    const counts = new Map<string, number>();
    for (const clip of allClips) {
      for (const tag of extractTags(clip.description)) {
        counts.set(tag, (counts.get(tag) ?? 0) + 1);
      }
    }
    return Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 12)
      .map(([tag]) => tag);
  }, [allClips]);

  const normalized = query.trim().toLowerCase();
  const tagTerm = normalized.startsWith("#") ? normalized.slice(1) : normalized;

  const matchedUsers = useMemo(() => {
    if (!normalized) return allUsers;
    return allUsers.filter(
      (user) =>
        user.username.toLowerCase().includes(tagTerm) ||
        user.displayName.toLowerCase().includes(tagTerm),
    );
  }, [allUsers, normalized, tagTerm]);

  const matchedClips = useMemo(() => {
    if (!normalized) return allClips;
    return allClips.filter((clip) => {
      const author = usersMap.get(clip.ownerId);
      const tags = extractTags(clip.description);
      const titleMatch = clip.title.toLowerCase().includes(normalized);
      const descMatch = (clip.description ?? "").toLowerCase().includes(normalized);
      const tagMatch = tags.some((tag) => tag.includes(tagTerm));
      const userMatch = author
        ? author.username.toLowerCase().includes(tagTerm) ||
          author.displayName.toLowerCase().includes(tagTerm)
        : false;
      return titleMatch || descMatch || tagMatch || userMatch;
    });
  }, [allClips, normalized, tagTerm, usersMap]);

  return (
    <section className="panel" aria-labelledby="search-heading">
      <div className="panel-header">
        <div>
          <h2 id="search-heading">Search Users & Clips</h2>
          <p className="muted">Find creators and audio clips by username, title, or #tags.</p>
        </div>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={loading}
          onClick={() => void loadDirectory()}
        >
          Refresh Index
        </button>
      </div>

      <div className="search-controls">
        <input
          type="search"
          aria-label="Search users and clips"
          placeholder="Search usernames, clip titles, or #tags…"
          value={query}
          onChange={(e) => setQuery(e.currentTarget.value)}
        />
        <div className="segmented-control" role="tablist" aria-label="Search scope">
          <button
            type="button"
            role="tab"
            aria-selected={scope === "all"}
            className={`seg-btn ${scope === "all" ? "active" : ""}`}
            onClick={() => setScope("all")}
          >
            All ({matchedUsers.length + matchedClips.length})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={scope === "clips"}
            className={`seg-btn ${scope === "clips" ? "active" : ""}`}
            onClick={() => setScope("clips")}
          >
            Clips ({matchedClips.length})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={scope === "users"}
            className={`seg-btn ${scope === "users" ? "active" : ""}`}
            onClick={() => setScope("users")}
          >
            Users ({matchedUsers.length})
          </button>
        </div>
      </div>

      {availableTags.length > 0 && (
        <div className="tag-row">
          <span className="muted">Popular tags:</span>
          {availableTags.map((tag) => (
            <button
              key={tag}
              type="button"
              className={`tag-chip ${tagTerm === tag ? "active" : ""}`}
              onClick={() => setQuery(`#${tag}`)}
            >
              #{tag}
            </button>
          ))}
        </div>
      )}

      {loading ? (
        <p className="muted" role="status">
          Searching…
        </p>
      ) : (
        <div className="search-results">
          {(scope === "all" || scope === "users") && (
            <div className="search-section">
              <h3>Users ({matchedUsers.length})</h3>
              {matchedUsers.length === 0 ? (
                <p className="muted">No matching users found.</p>
              ) : (
                <ul className="follow-list">
                  {matchedUsers.map((user) => {
                    const isFollowing = followingIds.has(user.id);
                    const isSelf = currentUser?.id === user.id;
                    return (
                      <li key={user.id} className="follow-list-item">
                        <button
                          type="button"
                          className="link-btn"
                          onClick={() => onSelectUser(user.id)}
                        >
                          <strong>{user.displayName}</strong>{" "}
                          <span className="muted">@{user.username}</span>
                        </button>
                        <div className="action-row">
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => onSelectUser(user.id)}
                          >
                            View Profile
                          </button>
                          {!isSelf && currentUser && (
                            <button
                              type="button"
                              className={`btn btn-sm ${
                                isFollowing ? "btn-following" : "btn-secondary"
                              }`}
                              onClick={() => void toggleFollow(user.id)}
                            >
                              {isFollowing ? "Following ✓" : "Follow"}
                            </button>
                          )}
                        </div>
                      </li>
                    );
                  })}
                </ul>
              )}
            </div>
          )}

          {(scope === "all" || scope === "clips") && (
            <div className="search-section">
              <h3>Clips ({matchedClips.length})</h3>
              {matchedClips.length === 0 ? (
                <p className="muted">No matching clips found.</p>
              ) : (
                <div className="clip-list">
                  {matchedClips.map((clip) => (
                    <ClipCard
                      key={clip.id}
                      clip={clip}
                      onSelectUser={onSelectUser}
                      onSelectTag={(tag) => setQuery(`#${tag}`)}
                      onDeleted={() => void loadDirectory()}
                    />
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
};
