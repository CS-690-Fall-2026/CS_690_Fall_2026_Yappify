import React, { useEffect, useState } from "react";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { formatApiError } from "../data/api";
import { formatDateTime } from "../utils/tags";

export interface AuthPanelProps {
  onOpenProfile?: (userId: string) => void;
}

export const AuthPanel: React.FC<AuthPanelProps> = ({ onOpenProfile }) => {
  const { currentUser, register, login, logout, updateProfile, deleteAccount } = useAuth();
  const { showError } = useAlerts();

  const [mode, setMode] = useState<"login" | "register">("login");
  const [loginIdentifier, setLoginIdentifier] = useState("");
  const [regUsername, setRegUsername] = useState("");
  const [regDisplayName, setRegDisplayName] = useState("");
  const [editUsername, setEditUsername] = useState(currentUser?.username ?? "");
  const [editDisplayName, setEditDisplayName] = useState(currentUser?.displayName ?? "");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // This panel also renders signed out, where the state above initialises empty.
  // Re-sync when the account changes (sign in, register, or a saved update) so the
  // fields always start from the signed-in user rather than a stale blank. The
  // armed delete confirmation is reset too: it was raised for a different account
  // and must never carry over to the next session.
  useEffect(() => {
    setEditUsername(currentUser?.username ?? "");
    setEditDisplayName(currentUser?.displayName ?? "");
    setConfirmDelete(false);
  }, [currentUser?.id, currentUser?.username, currentUser?.displayName]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = loginIdentifier.trim();
    if (!trimmed) {
      showError("Enter a username or user ID.");
      return;
    }
    setSubmitting(true);
    try {
      const asUserId = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(trimmed)
        ? trimmed
        : null;
      await login(asUserId !== null ? { userId: asUserId } : { username: trimmed });
      setLoginIdentifier("");
    } catch (err) {
      showError(formatApiError(err, "Login failed."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = regUsername.trim();
    if (!trimmed) {
      showError("Username is required.");
      return;
    }
    setSubmitting(true);
    try {
      await register(trimmed, regDisplayName);
      setRegUsername("");
      setRegDisplayName("");
    } catch (err) {
      showError(formatApiError(err, "Could not create account."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentUser) return;
    const nextUsername = editUsername.trim();
    const nextDisplay = editDisplayName.trim();
    if (!nextUsername && !nextDisplay) {
      showError("Provide a new username or display name.");
      return;
    }
    setSubmitting(true);
    try {
      await updateProfile({
        username: nextUsername || undefined,
        displayName: nextDisplay || undefined,
      });
    } catch (err) {
      showError(formatApiError(err, "Failed to update account."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async () => {
    setSubmitting(true);
    try {
      await deleteAccount();
      setConfirmDelete(false);
    } catch (err) {
      showError(formatApiError(err, "Failed to delete account."));
    } finally {
      setSubmitting(false);
    }
  };

  if (currentUser) {
    return (
      <section className="panel" aria-labelledby="account-heading">
        <div className="panel-header">
          <div>
            <h2 id="account-heading">Account Settings</h2>
            <p className="muted">
              Authenticated via <code>X-User-Id: {currentUser.id}</code>
            </p>
          </div>
          <div className="action-row">
            {onOpenProfile && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => onOpenProfile(currentUser.id)}
              >
                View Public Profile
              </button>
            )}
            <button type="button" className="btn btn-secondary" onClick={logout}>
              Sign Out
            </button>
          </div>
        </div>

        <div className="account-meta-grid">
          <div className="stat-box">
            <span className="stat-label">User ID</span>
            <strong>#{currentUser.id}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Username</span>
            <strong>@{currentUser.username}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Joined</span>
            <strong>{formatDateTime(currentUser.createdAt)}</strong>
          </div>
          <div className="stat-box">
            <span className="stat-label">Last Login</span>
            <strong>{formatDateTime(currentUser.lastLoginAt)}</strong>
          </div>
        </div>

        <form className="stack-form" onSubmit={handleUpdate}>
          <h3>Update Profile</h3>
          <div className="form-grid">
            <label className="field">
              <span>Username</span>
              <input
                type="text"
                maxLength={64}
                placeholder={currentUser.username}
                value={editUsername}
                disabled={submitting}
                onChange={(e) => setEditUsername(e.currentTarget.value)}
              />
            </label>
            <label className="field">
              <span>Display Name</span>
              <input
                type="text"
                maxLength={100}
                placeholder={currentUser.displayName}
                value={editDisplayName}
                disabled={submitting}
                onChange={(e) => setEditDisplayName(e.currentTarget.value)}
              />
            </label>
          </div>
          <div className="action-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Saving…" : "Save Changes"}
            </button>
          </div>
        </form>

        <div className="danger-zone">
          <h3>Danger Zone</h3>
          {!confirmDelete ? (
            <button
              type="button"
              className="btn btn-danger"
              disabled={submitting}
              onClick={() => setConfirmDelete(true)}
            >
              Delete Account
            </button>
          ) : (
            <div className="action-row">
              <span className="muted">This deletes your clips, comments, likes, and follows.</span>
              <button
                type="button"
                className="btn btn-danger"
                disabled={submitting}
                onClick={handleDelete}
              >
                Confirm Delete
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={submitting}
                onClick={() => setConfirmDelete(false)}
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </section>
    );
  }

  return (
    <section className="panel auth-panel" aria-labelledby="auth-heading">
      <div className="panel-header">
        <div>
          <h2 id="auth-heading">Sign In or Create Account</h2>
          <p className="muted">
            Uses header-based authentication (<code>X-User-Id</code>) with passwordless login.
          </p>
        </div>
        <div className="segmented-control" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            className={`seg-btn ${mode === "login" ? "active" : ""}`}
            onClick={() => setMode("login")}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            className={`seg-btn ${mode === "register" ? "active" : ""}`}
            onClick={() => setMode("register")}
          >
            Create Account
          </button>
        </div>
      </div>

      {mode === "login" ? (
        <form className="stack-form" onSubmit={handleLogin}>
          <label className="field">
            <span>Username or User ID</span>
            <input
              type="text"
              placeholder="e.g. demo_user or 1"
              value={loginIdentifier}
              disabled={submitting}
              onChange={(e) => setLoginIdentifier(e.currentTarget.value)}
            />
          </label>
          <div className="action-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Signing in…" : "Sign In"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={submitting}
              onClick={async () => {
                setSubmitting(true);
                try {
                  await login({ username: "demo_user" });
                } catch (err) {
                  showError(formatApiError(err, "Demo login failed."));
                } finally {
                  setSubmitting(false);
                }
              }}
            >
              Quick Sign In as Demo User
            </button>
          </div>
        </form>
      ) : (
        <form className="stack-form" onSubmit={handleRegister}>
          <div className="form-grid">
            <label className="field">
              <span>Username *</span>
              <input
                type="text"
                required
                maxLength={64}
                placeholder="e.g. audio_creator"
                value={regUsername}
                disabled={submitting}
                onChange={(e) => setRegUsername(e.currentTarget.value)}
              />
            </label>
            <label className="field">
              <span>Display Name (optional)</span>
              <input
                type="text"
                maxLength={100}
                placeholder="Shown on your profile & clips"
                value={regDisplayName}
                disabled={submitting}
                onChange={(e) => setRegDisplayName(e.currentTarget.value)}
              />
            </label>
          </div>
          <div className="action-row">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Creating account…" : "Create Account"}
            </button>
          </div>
        </form>
      )}
    </section>
  );
};
