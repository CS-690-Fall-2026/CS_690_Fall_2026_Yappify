# Yappify

**Yappify** is a short-form audio-sharing application developed for **CS 690**. Similar to a short-form video feed, Yappify focuses on audio: users can publish short recordings and browse clips from other creators without leaving the feed.

## Features

- Upload and publish audio clips with captions and tags.
- Browse a feed and play audio posts directly in the feed.
- Like and unlike posts, with persistent like counts.
- Follow creators and view their audio posts on their profiles.

## Tech stack

| Layer | Technology | Tests |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | Playwright |
| Backend | Python, FastAPI | pytest |

## Prerequisites

- Node.js and npm (verified with Node.js v25.1.0)
- Python 3 for the backend (`backend/requirements.txt` targets Python 3.14.10; also verified on Python 3.13.2)
- FFmpeg and FFprobe on your `PATH`. Version 9.1 is verified. 8.0.1 failed WebM/Opus validation on macOS, and versions in between have not been tested.
- git
- Chrome (or another Chromium browser), and a microphone for S-1

## Installation

One command from the repository root installs everything (frontend packages, Chromium, backend virtual environment, pinned Python dependencies):

```bash
make install
```

The equivalent steps, if you prefer them separately:

```bash
# Frontend
cd frontend
npm ci
npx playwright install chromium
cd ..

# Backend
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cd ..
```

## Run the application locally

One command starts both servers and stops both on Ctrl-C:

```bash
make run
```

Then open `http://localhost:5173`. To run them in separate terminals instead:

**Terminal 1: backend** (FastAPI on port 8000):

```bash
cd backend
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Clips are stored in SQLite at `backend/data/yappify.db`, which is created on first start. To use a different database file, set `YAPPIFY_DB_PATH`, for example `YAPPIFY_DB_PATH="$HOME/yappify-demo/yappify.db" .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.
- Do not set `YAPPIFY_TEST_MODE`. It enables a test-only route that deletes every clip.
- Check that it is running: `curl http://127.0.0.1:8000/api/health` should print `{"status":"ok"}`.

**Terminal 2: frontend** (Vite on port 5173):

```bash
cd frontend
npm run dev
```

Open `http://localhost:5173`. Vite forwards every `/api` request to the backend at `http://127.0.0.1:8000`. Set `YAPPIFY_API_URL` before `npm run dev` to use a different backend address.

## Try the story

Start both servers as described above, then open `http://localhost:5173` in Chrome. The page has two sections: **Record an Audio Clip** (S-1, AC-1) and **Upload an Audio Clip** (S-7, AC-7).

The backend saves clips, so they stay after a page reload and after a backend restart. There is one current recording and one current unpublished upload; a new one replaces the previous one.

### AC-1: record a clip (S-1)

1. Click **Record** and allow microphone access when Chrome asks. "Recording in progress..." appears and **Stop** becomes enabled.
2. Speak for a few seconds, then click **Stop**. A **Playback** section appears with a Play button, an audio player and the duration. Below it, "Saving recording…" changes to **"Recording saved."**
3. Click **Play** to hear the clip.
4. If the save fails, the page shows "Recording not saved. You can still play it here." and the clip stays playable in the page. If the page could not tell whether the save succeeded, it shows "We couldn't confirm whether a recording was saved. Newer recordings are not saved until it is confirmed." with a **Check again** button.
5. Error state: block microphone access for the site and click **Record**. The page shows "Microphone access is denied." and no recording starts.

### AC-7: upload an existing audio file (S-7)

1. Tick **I confirm that I own this audio or have permission to upload it**.
2. Click **Choose File** and pick an MP3, WAV or M4A file that is 60 seconds or shorter and 20 MB or smaller. "Checking audio…" appears while the file is checked.
3. The file name, its duration as `m:ss`, a playable audio player, an **Unpublished** label and a **Remove** button appear. Press play to hear the clip. **Remove** deletes the clip from the server. Publishing is out of scope for S-7.
4. Error states. Each shows a message and keeps any clip that is already saved:
   - Ownership box not ticked: "Please confirm that you own this audio or have permission to upload it."
   - Unsupported file such as `.ogg`: "Unsupported audio format. Please select MP3, WAV, or M4A."
   - File longer than 60 seconds: "Audio clips must be 60 seconds or shorter."

**Known limitation:** Chrome records in WebM, and the upload feature does not accept WebM. To upload a recording, first convert it, for example `ffmpeg -i recording.webm recording.mp3`.

### Check that the clips persist

1. After recording and uploading, reload the page. Both clips are still shown.
2. Stop the backend (Ctrl-C in terminal 1) and start it again with the same command and the same database. Reload the page. Both clips are still shown and play.
3. Optional API check: `curl http://127.0.0.1:8000/api/recordings/current` and `curl http://127.0.0.1:8000/api/uploads/current` return the saved clips.

### Screenshots (Final Milestone, Deliverable 5d)

These screenshots were taken manually in Chrome on 2026-12-07 by a team member, after the backend was restarted with the same database and the page was reloaded. The recording was made with a real microphone (an iPhone connected to a Mac), and the upload was `yappify-demo.mp3`. Results before and after the restart are recorded in [`evidence/final/persistence-check.txt`](evidence/final/persistence-check.txt) and `FINAL.md` §10.

- [01-after-restart-page.png](evidence/final/screens/01-after-restart-page.png): both saved clips after the restart and reload. The recording shows "Duration: 6.4s"; the upload shows `yappify-demo.mp3`, "Duration: 0:06", **Unpublished** and **Remove**.
- [02-ac1-recording-after-restart.png](evidence/final/screens/02-ac1-recording-after-restart.png): the saved recording playing after the restart (player at 0:02).
- [03-ac7-upload-after-restart.png](evidence/final/screens/03-ac7-upload-after-restart.png): the saved upload playing after the restart (player at 0:02).

### Milestone 2 screenshots

The nine screenshots under `evidence/screens/` are kept as Milestone 2 evidence. They show the earlier frontend-only app, before the backend existed, when nothing was saved. They were captured with Playwright by `frontend/scripts/capture-screens.mjs`; no real microphone or person was involved:

| Screenshot | Simulation used |
| --- | --- |
| 02, 03 | Chromium fake microphone streaming `frontend/tests/acceptance/fixtures/tone.wav`, with microphone permission granted by Playwright |
| 04 | Full Chromium build with a fake microphone and the microphone permission set to "denied" through the DevTools protocol (`Browser.setPermission`) |
| 05 | DevTools CPU throttling (50×) so the brief "Checking audio…" state stays on screen long enough to capture |
| 01, 06–09 | None; 06–09 upload WAV files generated in memory (a synthetic 440 Hz tone) |

## Run tests

One command runs every suite (backend unit/db/property, API acceptance, frontend acceptance/unit/integration/property/persistence, characterization):

```bash
make test
```

To load demo data into a running app (one 2-second WAV upload), from another terminal:

```bash
make demo
```

Run backend tests individually with `YAPPIFY_DB_PATH` pointing to a temporary file, so they never touch `backend/data/yappify.db`:

```bash
export YAPPIFY_DB_PATH="$(mktemp -d)/pytest.db"
```

1. **Frontend:** `cd frontend && npm test`. Playwright starts its own backend (temporary database, test mode, port 8001) and Vite (port 5174), then runs the AC-1 and AC-7 acceptance tests plus the rule, unit, integration, property and persistence suites.
2. **Characterization:** `cd frontend && npx playwright test -c playwright.characterization.config.ts`. This uses its own backend and Vite on ports 8002 and 5175.
3. **Backend:** `cd backend && .venv/bin/python -m pytest`.
4. **API acceptance** (from the repository root): `backend/.venv/bin/python -m pytest tests/api`.
5. **Coverage (optional):** `cd frontend && npm run test:coverage`, and `cd backend && .venv/bin/python -m pytest --cov=app --cov-report=term-missing`. Backend coverage fails below 80%.

## Project goals

- Allow users to load the next audio clip in under one second.
- Target at least **90% uptime** after deployment.

## Team

- **Joshua George** - Backend and authentication integration
- **Ben Shuster** - Frontend, interface design, accessibility, and SEO
- **Luke Hill** - DevOps, CI/CD, deployment, and quality assurance
