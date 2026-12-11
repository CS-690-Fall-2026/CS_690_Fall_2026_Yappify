import React, { useCallback, useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import {
  formatApiError,
  getUser,
  listFollowers,
  listFollowing,
  listUserClips,
  listUsers,
  type ClipResponse,
  type FollowResponse,
  type UserResponse,
} from "../data/api";
import { formatDateTime } from "../utils/tags";
import { ClipCard } from "./ClipCard";
import { PaginationControls } from "./PaginationControls";

export interface UserProfileViewProps {
  userId: string | null;
  onSelectUser: (userId: string) => void;
  onSelectTag?: (tag: string) => void;
  onRequireAuth?: () => void;
}

type ProfileTab = "clips" | "followers" | "following";

export const UserProfileView: React.FC<UserProfileViewProps> = ({
  userId,
  onSelectUser,
  onSelectTag,
  onRequireAuth,
}) => {
  const { currentUser, usersById, followingIds, cacheUsers, ensureUsersLoaded, toggleFollow } =
    useAuth();
  const { showError } = useAlerts();

  const resolvedUserId = userId ?? currentUser?.id ?? null;

  const [profileUser, setProfileUser] = useState<UserResponse | null>(null);
  const [directoryUsers, setDirectoryUsers] = useState<UserResponse[]>([]);
  const [tab, setTab] = useState<ProfileTab>("clips");

  const [clips, setClips] = useState<ClipResponse[]>([]);
  const [clipsPage, setClipsPage] = useState(1);
  const [clipsTotalPages, setClipsTotalPages] = useState(0);
  const [clipsTotal, setClipsTotal] = useState(0);

  const [followers, setFollowers] = useState<FollowResponse[]>([]);
  const [followersPage, setFollowersPage] = useState(1);
  const [followersTotalPages, setFollowersTotalPages] = useState(0);
  const [followersTotal, setFollowersTotal] = useState(0);

  const [following, setFollowing] = useState<FollowResponse[]>([]);
  const [followingPage, setFollowingPage] = useState(1);
  const [followingTotalPages, setFollowingTotalPages] = useState(0);
  const [followingTotal, setFollowingTotal] = useState(0);

  const [loading, setLoading] = useState(false);

  // Load a quick directory list so users can switch profiles easily.
  useEffect(() => {
    listUsers(1, 20)
      .then((res) => {
        setDirectoryUsers(res.items);
        cacheUsers(res.items);
      })
      .catch(() => undefined);
  }, [cacheUsers]);

  const loadProfileData = useCallback(
    async (targetId: number, cPage: number, erPage: number, ingPage: number) => {
      setLoading(true);
      try {
        const [userRes, clipsRes, followersRes, followingRes] = await Promise.all([
          getUser(targetId),
          listUserClips(targetId, cPage, 5),
          listFollowers(targetId, erPage, 10),
          listFollowing(targetId, ingPage, 10),
        ]);
        setProfileUser(userRes);
        cacheUsers([userRes]);

        setClips(clipsRes.items);
        setClipsTotal(clipsRes.total);
        setClipsTotalPages(clipsRes.totalPages);

        setFollowers(followersRes.items);
        setFollowersTotal(followersRes.total);
        setFollowersTotalPages(followersRes.totalPages);

        setFollowing(followingRes.items);
        setFollowingTotal(followingRes.total);
        setFollowingTotalPages(followingRes.totalPages);

        await ensureUsersLoaded([
          ...followersRes.items.map((f) => f.followerId),
          ...followingRes.items.map((f) => f.followedId),
        ]);
      } catch (err) {
        showError(formatApiError(err, "Could not load user profile."));
      } finally {
        setLoading(false);
      }
    },
    [cacheUsers, ensureUsersLoaded, showError],
  );

  useEffect(() => {
    setClipsPage(1);
    setFollowersPage(1);
    setFollowingPage(1);
    setTab("clips");
  }, [resolvedUserId]);

  useEffect(() => {
    if (resolvedUserId !== null) {
      void loadProfileData(resolvedUserId, clipsPage, followersPage, followingPage);
    } else {
      setProfileUser(null);
    }
  }, [clipsPage, followersPage, followingPage, loadProfileData, resolvedUserId]);

  if (resolvedUserId === null) {
    return (
      <section className="panel" aria-labelledby="profile-heading">
        <h2 id="profile-heading">Creator Profiles</h2>
        <p className="muted">Select a creator below or sign in to view your profile.</p>
        {directoryUsers.length > 0 && (
          <div className="user-chip-grid">
            {directoryUsers.map((u) => (
              <button
                key={u.id}
                type="button"
                className="user-card-btn"
                onClick={() => onSelectUser(u.id)}
              >
                <strong>{u.displayName}</strong>
                <span>@{u.username}</span>
              </button>
            ))}
          </div>
        )}
        {onRequireAuth && (
          <div className="action-row">
            <button type="button" className="btn btn-primary" onClick={onRequireAuth}>
              Sign In / Create Account
            </button>
          </div>
        )}
      </section>
    );
  }

  const isOwnProfile = currentUser?.id === resolvedUserId;
  const isFollowing = followingIds.has(resolvedUserId);

  const handleToggleFollow = async () => {
    await toggleFollow(resolvedUserId);
    void loadProfileData(resolvedUserId, clipsPage, followersPage, followingPage);
  };

  return (
    <section className="panel" aria-labelledby="profile-heading">
      {directoryUsers.length > 1 && (
        <div className="profile-switcher">
          <span className="muted">Creators:</span>
          <div className="profile-switcher-chips">
            {directoryUsers.map((u) => (
              <button
                key={u.id}
                type="button"
                className={`tag-chip ${u.id === resolvedUserId ? "active" : ""}`}
                onClick={() => onSelectUser(u.id)}
              >
                @{u.username}
              </button>
            ))}
          </div>
        </div>
      )}

      {profileUser ? (
        <>
          <div className="profile-banner">
            <div className="profile-identity">
              <div className="avatar-large" aria-hidden="true">
                {profileUser.displayName.slice(0, 1).toUpperCase()}
              </div>
              <div>
                <h2 id="profile-heading">{profileUser.displayName}</h2>
                <p className="muted">
                  @{profileUser.username} · Joined {formatDateTime(profileUser.createdAt)}
                </p>
              </div>
            </div>

            {!isOwnProfile && (
              <div className="profile-follow-actions">
                <span className={`follow-status-pill ${isFollowing ? "following" : ""}`}>
                  {isFollowing ? "Following ✓" : "Not following"}
                </span>
                <button
                  type="button"
                  className={`btn ${isFollowing ? "btn-secondary" : "btn-primary"}`}
                  aria-pressed={isFollowing}
                  onClick={() => void handleToggleFollow()}
                >
                  {isFollowing ? "Unfollow" : "Follow"}
                </button>
              </div>
            )}
          </div>

          <div className="account-meta-grid">
            <div className="stat-box">
              <span className="stat-label">Clips</span>
              <strong>{clipsTotal}</strong>
            </div>
            <div className="stat-box">
              <span className="stat-label">Followers</span>
              <strong>{followersTotal}</strong>
            </div>
            <div className="stat-box">
              <span className="stat-label">Following</span>
              <strong>{followingTotal}</strong>
            </div>
          </div>

          <div className="segmented-control" role="tablist" aria-label="Profile sections">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "clips"}
              className={`seg-btn ${tab === "clips" ? "active" : ""}`}
              onClick={() => setTab("clips")}
            >
              Clips ({clipsTotal})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "followers"}
              className={`seg-btn ${tab === "followers" ? "active" : ""}`}
              onClick={() => setTab("followers")}
            >
              Followers ({followersTotal})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "following"}
              className={`seg-btn ${tab === "following" ? "active" : ""}`}
              onClick={() => setTab("following")}
            >
              Following ({followingTotal})
            </button>
          </div>

          {loading && (
            <p className="muted" role="status">
              Updating profile…
            </p>
          )}

          {tab === "clips" && (
            <>
              {clips.length === 0 ? (
                <p className="muted">No uploaded clips yet.</p>
              ) : (
                <div className="clip-list">
                  {clips.map((clip) => (
                    <ClipCard
                      key={clip.id}
                      clip={clip}
                      onSelectUser={onSelectUser}
                      onSelectTag={onSelectTag}
                      onDeleted={() =>
                        void loadProfileData(resolvedUserId, clipsPage, followersPage, followingPage)
                      }
                    />
                  ))}
                </div>
              )}
              {clipsTotal > 0 && (
                <PaginationControls
                  page={clipsPage}
                  totalPages={clipsTotalPages}
                  total={clipsTotal}
                  onPageChange={setClipsPage}
                  disabled={loading}
                />
              )}
            </>
          )}

          {tab === "followers" && (
            <>
              {followers.length === 0 ? (
                <p className="muted">No followers yet.</p>
              ) : (
                <ul className="follow-list">
                  {followers.map((rel) => {
                    const user = usersById[rel.followerId];
                    const followingThis = followingIds.has(rel.followerId);
                    return (
                      <li key={rel.id} className="follow-list-item">
                        <button
                          type="button"
                          className="link-btn"
                          onClick={() => onSelectUser(rel.followerId)}
                        >
                          <strong>{user?.displayName ?? `User #${rel.followerId}`}</strong>{" "}
                          <span className="muted">
                            @{user?.username ?? `user${rel.followerId}`}
                          </span>
                        </button>
                        {currentUser && currentUser.id !== rel.followerId && (
                          <button
                            type="button"
                            className={`btn btn-sm ${
                              followingThis ? "btn-following" : "btn-secondary"
                            }`}
                            onClick={() => void toggleFollow(rel.followerId)}
                          >
                            {followingThis ? "Following ✓" : "Follow"}
                          </button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
              {followersTotal > 0 && (
                <PaginationControls
                  page={followersPage}
                  totalPages={followersTotalPages}
                  total={followersTotal}
                  onPageChange={setFollowersPage}
                  disabled={loading}
                />
              )}
            </>
          )}

          {tab === "following" && (
            <>
              {following.length === 0 ? (
                <p className="muted">Not following anyone yet.</p>
              ) : (
                <ul className="follow-list">
                  {following.map((rel) => {
                    const user = usersById[rel.followedId];
                    const followingThis = followingIds.has(rel.followedId);
                    return (
                      <li key={rel.id} className="follow-list-item">
                        <button
                          type="button"
                          className="link-btn"
                          onClick={() => onSelectUser(rel.followedId)}
                        >
                          <strong>{user?.displayName ?? `User #${rel.followedId}`}</strong>{" "}
                          <span className="muted">
                            @{user?.username ?? `user${rel.followedId}`}
                          </span>
                        </button>
                        {currentUser && currentUser.id !== rel.followedId && (
                          <button
                            type="button"
                            className={`btn btn-sm ${
                              followingThis ? "btn-following" : "btn-secondary"
                            }`}
                            onClick={() => void toggleFollow(rel.followedId)}
                          >
                            {followingThis ? "Following ✓" : "Follow"}
                          </button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}
              {followingTotal > 0 && (
                <PaginationControls
                  page={followingPage}
                  totalPages={followingTotalPages}
                  total={followingTotal}
                  onPageChange={setFollowingPage}
                  disabled={loading}
                />
              )}
            </>
          )}
        </>
      ) : (
        <p className="muted" role="status">
          Loading profile…
        </p>
      )}
    </section>
  );
};
