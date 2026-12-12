import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  deleteUser,
  followUser,
  formatApiError,
  getUser,
  listFollowing,
  loginUser,
  registerUser,
  setViewerId,
  unfollowUser,
  updateUser,
  type UserResponse,
} from "../data/api";
import { useAlerts } from "./AlertContext";

const STORAGE_KEY = "yappify_auth_user_id";

interface AuthContextValue {
  currentUser: UserResponse | null;
  authReady: boolean;
  usersById: Readonly<Record<number, UserResponse>>;
  followingIds: ReadonlySet<number>;
  register: (username: string, displayName?: string) => Promise<UserResponse>;
  login: (identifier: { username?: string; userId?: string }) => Promise<UserResponse>;
  logout: () => void;
  updateProfile: (payload: { username?: string; displayName?: string }) => Promise<UserResponse>;
  deleteAccount: () => Promise<void>;
  cacheUsers: (users: readonly UserResponse[]) => void;
  ensureUsersLoaded: (userIds: readonly string[]) => Promise<void>;
  refreshFollowing: () => Promise<void>;
  toggleFollow: (targetUserId: number) => Promise<boolean>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const USER_ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function readStoredUserId(): string | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw || !USER_ID_RE.test(raw)) return null;
    return raw.toLowerCase();
  } catch {
    return null;
  }
}

function writeStoredUserId(userId: string | null): void {
  try {
    if (userId === null) {
      localStorage.removeItem(STORAGE_KEY);
    } else {
      localStorage.setItem(STORAGE_KEY, String(userId));
    }
  } catch {
    // Ignore storage quota / privacy mode failures.
  }
}

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { showSuccess, showError, showInfo } = useAlerts();
  const [currentUser, setCurrentUser] = useState<UserResponse | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [usersById, setUsersById] = useState<Record<string, UserResponse>>({});
  const [followingIds, setFollowingIds] = useState<Set<string>>(new Set());
  const inFlightUserFetches = useRef<Map<string, Promise<UserResponse | null>>>(new Map());
  const usersByIdRef = useRef<Record<string, UserResponse>>({});
  usersByIdRef.current = usersById;

  // Every request carries the viewer so reads can fill `likedByMe`; keep it in step with auth.
  useEffect(() => {
    setViewerId(currentUser?.id ?? null);
  }, [currentUser?.id]);

  const cacheUsers = useCallback((users: readonly UserResponse[]) => {
    if (users.length === 0) return;
    setUsersById((prev) => {
      let changed = false;
      const next = { ...prev };
      for (const user of users) {
        const existing = next[user.id];
        if (
          !existing ||
          existing.username !== user.username ||
          existing.displayName !== user.displayName ||
          existing.lastLoginAt !== user.lastLoginAt
        ) {
          next[user.id] = user;
          changed = true;
        }
      }
      return changed ? next : prev;
    });
  }, []);

  const ensureUsersLoaded = useCallback(
    async (userIds: readonly string[]) => {
      const missing = Array.from(
        new Set(userIds.filter((id) => USER_ID_RE.test(id) && !usersByIdRef.current[id])),
      );
      if (missing.length === 0) return;

      const results = await Promise.all(
        missing.map(async (id) => {
          const existingPromise = inFlightUserFetches.current.get(id);
          if (existingPromise) return existingPromise;
          const promise = getUser(id)
            .catch(() => null)
            .finally(() => {
              inFlightUserFetches.current.delete(id);
            });
          inFlightUserFetches.current.set(id, promise);
          return promise;
        }),
      );
      cacheUsers(results.filter((u): u is UserResponse => u !== null));
    },
    [cacheUsers],
  );

  const loadAllFollowing = useCallback(async (userId: string) => {
    const next = new Set<number>();
    let page = 1;
    let totalPages = 1;
    do {
      const res = await listFollowing(userId, page, 100);
      for (const item of res.items) {
        next.add(item.followedId);
      }
      totalPages = res.totalPages;
      page++;
    } while (page <= totalPages && page <= 20);
    setFollowingIds(next);
  }, []);

  const refreshFollowing = useCallback(async () => {
    if (!currentUser) {
      setFollowingIds(new Set());
      return;
    }
    try {
      await loadAllFollowing(currentUser.id);
    } catch {
      // Keep previous following set if refresh fails.
    }
  }, [currentUser, loadAllFollowing]);

  useEffect(() => {
    let cancelled = false;
    const storedId = readStoredUserId();
    if (storedId === null) {
      setAuthReady(true);
      return;
    }
    getUser(storedId)
      .then(async (user) => {
        if (cancelled) return;
        setCurrentUser(user);
        cacheUsers([user]);
        await loadAllFollowing(user.id).catch(() => undefined);
      })
      .catch(() => {
        if (!cancelled) {
          writeStoredUserId(null);
          setCurrentUser(null);
          setFollowingIds(new Set());
        }
      })
      .finally(() => {
        if (!cancelled) setAuthReady(true);
      });
    return () => {
      cancelled = true;
    };
  }, [cacheUsers, loadAllFollowing]);

  const register = useCallback(
    async (username: string, displayName?: string) => {
      const user = await registerUser({
        username: username.trim(),
        displayName: displayName?.trim() ? displayName.trim() : undefined,
      });
      writeStoredUserId(user.id);
      setCurrentUser(user);
      cacheUsers([user]);
      setFollowingIds(new Set());
      showSuccess(`Welcome, @${user.username}! Account created (ID #${user.id}).`);
      return user;
    },
    [cacheUsers, showSuccess],
  );

  const login = useCallback(
    async (identifier: { username?: string; userId?: string }) => {
      const user = await loginUser(identifier);
      writeStoredUserId(user.id);
      setCurrentUser(user);
      cacheUsers([user]);
      await loadAllFollowing(user.id).catch(() => undefined);
      showSuccess(`Signed in as @${user.username}.`);
      return user;
    },
    [cacheUsers, loadAllFollowing, showSuccess],
  );

  const logout = useCallback(() => {
    writeStoredUserId(null);
    setCurrentUser(null);
    setFollowingIds(new Set());
    showInfo("Signed out.");
  }, [showInfo]);

  const updateProfile = useCallback(
    async (payload: { username?: string; displayName?: string }) => {
      if (!currentUser) {
        throw new Error("Sign in to update your profile.");
      }
      const updated = await updateUser(currentUser.id, payload, currentUser.id);
      setCurrentUser(updated);
      cacheUsers([updated]);
      showSuccess("Profile updated.");
      return updated;
    },
    [cacheUsers, currentUser, showSuccess],
  );

  const deleteAccount = useCallback(async () => {
    if (!currentUser) {
      throw new Error("Sign in to delete your account.");
    }
    const deletedId = currentUser.id;
    await deleteUser(deletedId, deletedId);
    writeStoredUserId(null);
    setCurrentUser(null);
    setFollowingIds(new Set());
    setUsersById((prev) => {
      const next = { ...prev };
      delete next[deletedId];
      return next;
    });
    showSuccess("Account deleted.");
  }, [currentUser, showSuccess]);

  const toggleFollow = useCallback(
    async (targetUserId: number): Promise<boolean> => {
      if (!currentUser) {
        showError("Please sign in to follow creators.");
        return false;
      }
      if (currentUser.id === targetUserId) {
        showError("You cannot follow yourself.");
        return false;
      }
      const currentlyFollowing = followingIds.has(targetUserId);
      try {
        if (currentlyFollowing) {
          await unfollowUser(targetUserId, currentUser.id);
          setFollowingIds((prev) => {
            const next = new Set(prev);
            next.delete(targetUserId);
            return next;
          });
          const targetName = usersByIdRef.current[targetUserId]?.username;
          showSuccess(targetName ? `Unfollowed @${targetName}.` : "Unfollowed user.");
          return false;
        } else {
          await followUser(targetUserId, currentUser.id);
          setFollowingIds((prev) => new Set(prev).add(targetUserId));
          const targetName = usersByIdRef.current[targetUserId]?.username;
          showSuccess(targetName ? `Now following @${targetName}.` : "Following user.");
          return true;
        }
      } catch (err) {
        showError(formatApiError(err, "Could not update follow status."));
        await refreshFollowing();
        return currentlyFollowing;
      }
    },
    [currentUser, followingIds, refreshFollowing, showError, showSuccess],
  );

  const value = useMemo<AuthContextValue>(
    () => ({
      currentUser,
      authReady,
      usersById,
      followingIds,
      register,
      login,
      logout,
      updateProfile,
      deleteAccount,
      cacheUsers,
      ensureUsersLoaded,
      refreshFollowing,
      toggleFollow,
    }),
    [
      currentUser,
      authReady,
      usersById,
      followingIds,
      register,
      login,
      logout,
      updateProfile,
      deleteAccount,
      cacheUsers,
      ensureUsersLoaded,
      refreshFollowing,
      toggleFollow,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
