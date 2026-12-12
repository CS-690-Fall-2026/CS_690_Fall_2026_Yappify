// Signed-in viewer identity persisted in the browser.
//
// AuthContext restores the account from this key asynchronously, but the first feed request
// after a reload can be issued before that finishes. `apiFetch` therefore falls back to the
// stored id so a page that reloads signed in is never read anonymously (which would report
// `likedByMe: false` for the viewer's own likes until a manual refresh).

export const AUTH_STORAGE_KEY = "yappify_auth_user_id";

export const USER_ID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function readStoredUserId(): string | null {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    if (!raw || !USER_ID_RE.test(raw)) return null;
    return raw.toLowerCase();
  } catch {
    return null;
  }
}

export function writeStoredUserId(userId: string | null): void {
  try {
    if (userId === null) {
      localStorage.removeItem(AUTH_STORAGE_KEY);
    } else {
      localStorage.setItem(AUTH_STORAGE_KEY, String(userId));
    }
  } catch {
    // Ignore storage quota / privacy mode failures.
  }
}
