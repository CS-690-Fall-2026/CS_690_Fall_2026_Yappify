import React, { useState } from "react";
import { AlertBanner } from "./components/AlertBanner";
import { AuthPanel } from "./components/AuthPanel";
import { FeedView } from "./components/FeedView";
import { HomeView } from "./components/HomeView";
import { MyClipsView } from "./components/MyClipsView";
import { PublishClipForm } from "./components/PublishClipForm";
import { SearchView } from "./components/SearchView";
import { SwipeFeedPlayer } from "./components/SwipeFeedPlayer";
import { UserProfileView } from "./components/UserProfileView";
import { AlertProvider } from "./context/AlertContext";
import { AuthProvider, useAuth } from "./context/AuthContext";

type AppTab =
  | "home"
  | "feed"
  | "swipe"
  | "publish"
  | "my-clips"
  | "search"
  | "profile"
  | "account";

const NAV_ITEMS: readonly { id: AppTab; label: string; shortLabel: string }[] = [
  { id: "home", label: "Home", shortLabel: "Home" },
  { id: "feed", label: "Feed", shortLabel: "Feed" },
  { id: "swipe", label: "Swipe Feed", shortLabel: "Swipe" },
  { id: "publish", label: "Upload Clip", shortLabel: "Upload" },
  { id: "my-clips", label: "My Clips", shortLabel: "Mine" },
  { id: "search", label: "Search", shortLabel: "Search" },
  { id: "profile", label: "Profiles", shortLabel: "Profiles" },
];

const AppShell: React.FC = () => {
  const { currentUser } = useAuth();
  const [activeTab, setActiveTab] = useState<AppTab>("home");
  const [profileUserId, setProfileUserId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  const openProfile = (userId: number) => {
    setProfileUserId(userId);
    setActiveTab("profile");
  };

  const openTagSearch = (tag: string) => {
    setSearchQuery(`#${tag}`);
    setActiveTab("search");
  };

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <button
            type="button"
            className="brand-block brand-btn"
            onClick={() => setActiveTab("home")}
          >
            <h1 className="brand-title">Yappify</h1>
            <span className="brand-tagline">Short-form audio</span>
          </button>

          <nav className="desktop-nav" aria-label="Primary navigation">
            {NAV_ITEMS.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`nav-btn ${activeTab === item.id ? "active" : ""}`}
                aria-current={activeTab === item.id ? "page" : undefined}
                onClick={() => setActiveTab(item.id)}
              >
                {item.label}
              </button>
            ))}
          </nav>

          <div className="header-auth">
            {currentUser ? (
              <button
                type="button"
                className={`user-pill-btn ${activeTab === "account" ? "active" : ""}`}
                onClick={() => setActiveTab("account")}
              >
                <span className="avatar-circle small" aria-hidden="true">
                  {currentUser.displayName.slice(0, 1).toUpperCase()}
                </span>
                <span>@{currentUser.username}</span>
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => setActiveTab("account")}
              >
                Sign In
              </button>
            )}
          </div>
        </div>
      </header>

      <AlertBanner />

      <main className="app-main">
        {activeTab === "home" && (
          <HomeView
            onOpenFeed={() => setActiveTab("feed")}
            onOpenSwipeFeed={() => setActiveTab("swipe")}
            onOpenUpload={() => setActiveTab("publish")}
            onOpenSearch={() => setActiveTab("search")}
            onOpenAccount={() => setActiveTab("account")}
            onSelectUser={openProfile}
            onSelectTag={openTagSearch}
          />
        )}

        {activeTab === "feed" && (
          <FeedView
            onSelectUser={openProfile}
            onSelectTag={openTagSearch}
            onOpenSwipeFeed={() => setActiveTab("swipe")}
            onOpenUpload={() => setActiveTab("publish")}
          />
        )}

        {activeTab === "swipe" && (
          <SwipeFeedPlayer
            onSelectUser={openProfile}
            onSelectTag={openTagSearch}
            onOpenUpload={() => setActiveTab("publish")}
          />
        )}

        {activeTab === "publish" && (
          <PublishClipForm
            onUploaded={() => setActiveTab("my-clips")}
            onRequireAuth={() => setActiveTab("account")}
          />
        )}

        {activeTab === "my-clips" && (
          <MyClipsView
            onOpenUpload={() => setActiveTab("publish")}
            onRequireAuth={() => setActiveTab("account")}
            onSelectUser={openProfile}
            onSelectTag={openTagSearch}
          />
        )}

        {activeTab === "search" && (
          <SearchView initialQuery={searchQuery} onSelectUser={openProfile} />
        )}

        {activeTab === "profile" && (
          <UserProfileView
            userId={profileUserId}
            onSelectUser={openProfile}
            onSelectTag={openTagSearch}
            onRequireAuth={() => setActiveTab("account")}
          />
        )}

        {activeTab === "account" && <AuthPanel onOpenProfile={openProfile} />}
      </main>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`mobile-nav-btn ${activeTab === item.id ? "active" : ""}`}
            aria-current={activeTab === item.id ? "page" : undefined}
            onClick={() => setActiveTab(item.id)}
          >
            {item.shortLabel}
          </button>
        ))}
        <button
          type="button"
          className={`mobile-nav-btn ${activeTab === "account" ? "active" : ""}`}
          aria-current={activeTab === "account" ? "page" : undefined}
          onClick={() => setActiveTab("account")}
        >
          {currentUser ? "Account" : "Sign In"}
        </button>
      </nav>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AlertProvider>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </AlertProvider>
  );
};

export default App;
