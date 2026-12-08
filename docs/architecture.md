# Yappify Architecture

## Single-Request Flow (Story S-7: Upload an Audio Clip)

When a creator confirms ownership and selects a file, `handleFileChange` in [`UploadClip.tsx`](../frontend/src/components/UploadClip.tsx) calls `uploadAudio(file, { ownershipConfirmed })` in [`upload.ts`](../frontend/src/audio/upload.ts), which runs the browser pre-checks (extension and declared MIME type for MP3/WAV/M4A, the 20 MB size limit, byte readability, codec decodability, and the 60-second limit). `setUnpublishedClip` in [`clips.ts`](../frontend/src/data/clips.ts) then POSTs the original bytes to `/api/uploads?fileName=…&ownershipConfirmed=true` through the Vite `/api` proxy. FastAPI enforces VR-01 in order (ownership, declared format, streamed size limit, non-empty body, FFprobe container check, strict FFmpeg decode, sample-derived duration), then replaces the user's single upload slot inside one `BEGIN IMMEDIATE` transaction, re-reads the stored BLOB and verifies its SHA-256 before commit. The 201 response carries the clip id and `audioUrl`; the page fetches those bytes once from `GET /api/clips/{id}/audio` and plays them from a Blob URL, and on reload it rehydrates the same clip from `GET /api/uploads/current`. Recording (S-1) follows the same path through `POST /api/recordings` and its own slot, with no 60-second cap.

## Key Quality Attributes

1. **Data Integrity (Reliable Audio & Persistence):** Yappify's core value is recording, uploading, and playing short audio clips. Validating format, size (≤ 20 MB), readability, codec decodability, and duration (≤ 60 s) before accepting a clip—and leaving any previously accepted clip intact when a new file fails validation—keeps corrupted or unplayable clips out of the SQLite database.
2. **Response Time:** Creators expect immediate feedback when recording or previewing clips. `upload.ts` checks only a 1-byte slice for readability and loads `preload="metadata"` (bounded by a 10-second `METADATA_TIMEOUT_MS`), while [`AudioRecorder.tsx`](../frontend/src/components/AudioRecorder.tsx) and `UploadedClipView.tsx` play local `blob:` URLs immediately without waiting on server round-trips.
3. **Ease of Change:** Clip persistence stays behind `clips.ts` (`getCurrentUser`, `getUnpublishedClip`, `setUnpublishedClip`, `removeUnpublishedClip`), now async over `data/api.ts`. The page never talks to SQLite directly, so adding feed, likes, follows, and profile stories means new endpoints and components, not rewriting the recording or upload UI.

## System Diagram

![Yappify System Diagram](./architecture.png)
