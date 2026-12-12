# Yappify

**Yappify** is a short-form audio-sharing application developed for **CS 690**. Similar to a short-form video feed, Yappify focuses on audio: users can publish short recordings and browse clips from other creators without leaving the feed.

## Features

- Record or upload audio, then publish clips with a title, description, #tags and optional transcript.
- Browse a feed, a swipe player and search; play clips inline with a visualizer.
- Accounts (username only, no password), likes with persistent counts, comments.
- Follow creators and view their clips, followers and following on their profiles.
- Optional automatic transcription (S-11): clips are transcribed in the background with a local [faster-whisper](https://github.com/SYSTRAN/faster-whisper) model and the text is shown under each player. Off by default; see [Automatic transcription](#automatic-transcription-optional).

## Tech stack

| Layer | Technology | Tests |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | Playwright |
| Backend | Python, FastAPI | pytest |

## Prerequisites

- Node.js and npm (verified with Node.js v25.1.0)
- Python 3 for the backend (`backend/requirements.txt` targets Python 3.14.10; also verified on Python 3.13.2)
- FFmpeg and FFprobe **9.1 or newer**. You do not install these by hand: `make install`, `make run`, `make test` and `make demo` all provision them through `scripts/toolchain.sh`, which keeps a system pair that already meets the floor and otherwise downloads the pinned static 9.1 build into `.toolchain/`, verifying its SHA-256 first (the directory is gitignored). 8.0.x — what Ubuntu 26.04 ships — decodes browser WebM/Opus correctly but logs `Error parsing Opus packet header.` on stderr, which the validator rejects, so the backend refuses to start on it instead of failing every recording.
- git
- Chrome (or another Chromium browser), and a microphone for S-1

## Installation

One command from the repository root installs everything (the media toolchain, frontend packages, Chromium, backend virtual environment, pinned Python dependencies):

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

## Automatic transcription (optional)

Yappify can transcribe every recorded, uploaded and published clip on your own machine with the
multilingual Whisper `base` model (CPU, int8). Nothing is sent to an external service. The text appears
under the clip's player, together with the detected language, a **Copy text** button and, for the clip
owner, a **Retry** button if transcription failed. The creator's own transcript stays separate.
Transcription is **off by default**: the app and every test suite run without the extra packages.

**1. Install the optional packages and download the model once** (about 205 MB of packages plus 145 MB
for the model, stored in the Hugging Face cache in your home directory, not in the repository):

```bash
cd backend
.venv/bin/python -m pip install -r requirements.txt -r requirements-transcription.txt
.venv/bin/python ../scripts/download_whisper_model.py          # downloads "base"
```

On Windows use `.venv\Scripts\python` instead of `.venv/bin/python`.

**2. Start the backend with transcription enabled** (then start the frontend as usual):

```bash
cd backend
YAPPIFY_TRANSCRIPTION_ENGINE=faster-whisper .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Windows PowerShell: `$env:YAPPIFY_TRANSCRIPTION_ENGINE="faster-whisper"; .venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.

When enabled, clips saved earlier (or while transcription was off) are transcribed automatically in
the background. Jobs survive restarts. Saving and playing audio never waits for transcription.

| Variable | Default | Meaning |
| --- | --- | --- |
| `YAPPIFY_TRANSCRIPTION_ENGINE` | `off` | `off` or `faster-whisper` |
| `YAPPIFY_WHISPER_MODEL` | `base` | Model name (`tiny`, `base`, `small`, …) or a local model directory |
| `YAPPIFY_WHISPER_DEVICE` / `YAPPIFY_WHISPER_COMPUTE_TYPE` | `cpu` / `int8` | Passed to faster-whisper |
| `YAPPIFY_WHISPER_CPU_THREADS` | `4` | Inference threads |
| `YAPPIFY_WHISPER_ALLOW_DOWNLOAD` | `0` | `1` lets the server download a missing model; by default it never goes online |
| `YAPPIFY_TRANSCRIPTION_MAX_AUDIO_SECONDS` | `600` | Longer clips fail with "too long" (bounds memory) |
| `YAPPIFY_TRANSCRIPTION_TIMEOUT_SECONDS` | `300` | **Soft** limit, checked between segments; it cannot interrupt a running native call |
| `YAPPIFY_TRANSCRIPTION_MAX_ATTEMPTS` | `3` | Times one job may be started (for example across crashes) before it is marked failed |

Platform status: **verified end to end on macOS (Apple silicon) with Python 3.13.2.** Windows and Linux
(x86_64, aarch64) on Python 3.13/3.14 resolve to prebuilt wheels but have **not been run**; Intel Macs
need Python 3.13 or older. Run one backend process only (`uvicorn --workers 1`, the default). Using a
different model than `base` requires downloading it first with
`scripts/download_whisper_model.py --model <name>`.

## Try the story

Start both servers as described above, then open `http://localhost:5173` in Chrome. The app is a
tabbed shell: Feed, Upload Clip, My Clips, Search and Profiles. The feed is the landing view.

### Create an account first

Publishing, liking and commenting need a user. Click **Sign In** (top right), choose **Create
Account**, enter a username and submit. There is no password: the app stores your user UUID in
`localStorage` and sends it as `X-User-Id`. Ids are UUIDv7 strings generated by the server; the
seeded demo user is `demo_user`, and `yappify` is the service account that publishes the demo clip.

### Browse as a guest

Logged-out visitors can read the feed, play every clip and like them on this device; commenting
and publishing need an account. Likes made while signed out are stored locally and imported into
your account when you sign in.

The first card, "oof" by the seeded service account `yappify`, is a real published clip — same
card, player and like button as any other. `backend/app/seed.py` synthesizes a 1.1 s placeholder WAV
on startup and seeds the clip plus one like; the original Roblox death sound is copyrighted, so the
tone is generated, not sampled. Delete the row and it is re-created on the next start.

### AC-1: record a clip (S-1)

1. Open **Upload Clip**, then the **Record Audio** tab.
2. Click **Start Recording** and allow microphone access. **Stop Recording** becomes enabled.
3. After Stop, the recording is converted to WAV and a preview appears with a player, its name and
   duration, and a **Play** button.
4. Enter a title (or keep the auto-filled one) and click **Publish Clip**. The clip appears in
   **My Clips** and in the **Feed**.
5. Error state: block microphone access for the site and start recording. The panel reports the
   failure and no recording starts.

### AC-7: upload an existing audio file (S-7)

1. In **Upload Clip** (file mode), tick **I confirm that I own this audio or have permission to upload it**.
2. Pick an MP3, WAV or M4A file of 60 seconds or less and 20 MB or smaller. Its name, duration and
   a preview player appear while the browser pre-checks the file.
3. Add a title (auto-filled from the file name), optionally a description with `#tags` and a
   transcript, then click **Publish Clip**.
4. Error states show a message and never replace the current selection:
   - Ownership box not ticked: "Please confirm that you own this audio or have permission to upload it."
   - Unsupported file such as `.ogg`: "Unsupported audio format. Please select MP3, WAV, or M4A."
   - Longer than 60 seconds: "Audio clips must be 60 seconds or shorter."
   - Larger than 20 MB: "Audio files must be 20 MB or smaller."

Recordings are converted to WAV in the browser before publishing, so the earlier WebM upload
limitation no longer applies.

### Feed, likes, comments, search, profiles

- **Feed** plays clips inline; each card has a like toggle with a persistent count and a comment
  thread where you can add and delete your own comments.
- **Feed → Swipe** opens the same clips as a full-screen swipe deck with a canvas visualizer and the transcript.
- **Search** matches titles, descriptions and `#tags`; **Profiles** shows a creator's clips and
  supports follow/unfollow with follower and following lists.

### Check that the clips persist

1. Publish at least one clip, then reload the page. It is still in **My Clips** and the **Feed**.
2. Stop the backend (Ctrl-C in terminal 1) and start it again with the same database. Reload. The
   clip is still there and plays.
3. Optional API check: `curl http://127.0.0.1:8000/api/clips?page=1&pageSize=5` and
   `curl http://127.0.0.1:8000/api/users/me`.

### Screenshots (Final Milestone, Deliverable 5d — v1 UI, kept as evidence)

These screenshots were taken manually in Chrome on 2026-12-07 by a team member, after the backend was restarted with the same database and the page was reloaded. The recording was made with a real microphone (an iPhone connected to a Mac), and the upload was `yappify-demo.mp3`. Results before and after the restart are recorded in [`evidence/final/persistence-check.txt`](evidence/final/persistence-check.txt) and `FINAL.md` §10.

- [01-after-restart-page.png](evidence/final/screens/01-after-restart-page.png): both saved clips after the restart and reload. The recording shows "Duration: 6.4s"; the upload shows `yappify-demo.mp3`, "Duration: 0:06", **Unpublished** and **Remove**.
- [02-ac1-recording-after-restart.png](evidence/final/screens/02-ac1-recording-after-restart.png): the saved recording playing after the restart (player at 0:02).
- [03-ac7-upload-after-restart.png](evidence/final/screens/03-ac7-upload-after-restart.png): the saved upload playing after the restart (player at 0:02).

### Milestone 2 screenshots (v1 UI, kept as evidence)

The nine screenshots under `evidence/screens/` are kept as Milestone 2 evidence. They show the earlier frontend-only app, before the backend existed, when nothing was saved. They were captured with Playwright by `frontend/scripts/capture-screens.mjs`; no real microphone or person was involved:

| Screenshot | Simulation used |
| --- | --- |
| 02, 03 | Chromium fake microphone streaming `frontend/tests/acceptance/fixtures/tone.wav`, with microphone permission granted by Playwright |
| 04 | Full Chromium build with a fake microphone and the microphone permission set to "denied" through the DevTools protocol (`Browser.setPermission`) |
| 05 | DevTools CPU throttling (50×) so the brief "Checking audio…" state stays on screen long enough to capture |
| 01, 06–09 | None; 06–09 upload WAV files generated in memory (a synthetic 440 Hz tone) |

## Run tests

One command runs every gating suite (backend unit/db/property, API acceptance, frontend
acceptance/unit/integration/property):

```bash
make test
```

The characterization suite records the retired v1 data module and is expected to diverge; run it
on its own with `make characterize`.

To load demo data into a running app (one 2-second WAV upload), from another terminal:

```bash
make demo
```

Run backend tests individually with `YAPPIFY_DB_PATH` pointing to a temporary file, so they never touch `backend/data/yappify.db`:

```bash
export YAPPIFY_DB_PATH="$(mktemp -d)/pytest.db"
```

1. **Frontend:** `cd frontend && npm test`. Playwright starts its own backend (temporary database, test mode, port 8001) and Vite (port 5174), then runs the AC-1 and AC-7 acceptance tests, the new-UI end-to-end spec, and the unit and property suites.
2. **Characterization (expected divergence):** `make characterize`. It records the retired v1 `clips.ts` module and currently diverges on 9 of 44 cases.
3. **Backend:** `cd backend && .venv/bin/python -m pytest`.
4. **API acceptance** (from the repository root): `backend/.venv/bin/python -m pytest tests/api`, and for S-11 `backend/.venv/bin/python -m pytest tests/api_s11`. Automated tests never load a real Whisper model: they use a scripted fake engine or keep transcription off.
5. **Coverage (optional):** `cd frontend && npm run test:coverage`, and `cd backend && .venv/bin/python -m pytest --cov=app --cov-report=term-missing`. Backend coverage fails below 80%.

## Project goals

- Allow users to load the next audio clip in under one second.
- Target at least **90% uptime** after deployment.

## Team

- **Joshua George** - Backend and authentication integration
- **Ben Shuster** - Frontend, interface design, accessibility, and SEO
- **Luke Hill** - DevOps, CI/CD, deployment, and quality assurance
