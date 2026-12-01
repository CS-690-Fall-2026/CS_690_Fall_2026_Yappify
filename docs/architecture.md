# Yappify Architecture

## Single-Request Flow (Story S-7: Upload an Audio Clip)

When a creator checks the ownership confirmation box, clicks **Choose audio file** in [`UploadClip.tsx`](../src/components/UploadClip.tsx), and selects a file, `handleFileChange` calls `uploadAudio(file, { ownershipConfirmed })` in [`upload.ts`](../src/audio/upload.ts), which validates ownership confirmation, file extension and MIME type (MP3, WAV, or M4A), the 20 MB size limit, byte readability, browser codec decodability, and the 60-second duration limit via a detached `<audio>` element. In the current frontend-only build, `UploadClip` passes the accepted `UploadResult` to `setUnpublishedClip` in [`clips.ts`](../src/data/clips.ts), which stores the clip in browser memory with a generated `clip-N` ID and mock `ownerId` (`user-1`) and returns the `UnpublishedClip` to React state so [`UploadedClipView.tsx`](../src/components/UploadedClipView.tsx) creates a `blob:` URL and renders the file name, formatted duration, `"Unpublished"` status, and audio player. Once the planned Python/FastAPI `backend/` replaces `clips.ts` (as noted in `clips.ts` and `AGENTS.md`), that same boundary will send an HTTP request to the FastAPI API, which will write the clip record (metadata, ownership, status, and audio reference) to the database and return the saved clip JSON so the page renders the persisted clip and playable stream.

## Key Quality Attributes

1. **Data Integrity (Reliable Audio & Persistence):** Yappify's core value is recording, uploading, and playing short audio clips. Validating format, size (≤ 20 MB), readability, codec decodability, and duration (≤ 60 s) before accepting a clip—and leaving any previously accepted clip intact when a new file fails validation—prevents corrupted or unplayable clips from reaching application state or the future database.
2. **Response Time:** Creators expect immediate feedback when recording or previewing clips. `upload.ts` checks only a 1-byte slice for readability and loads `preload="metadata"` (bounded by a 10-second `METADATA_TIMEOUT_MS`), while [`AudioRecorder.tsx`](../src/components/AudioRecorder.tsx) and `UploadedClipView.tsx` play local `blob:` URLs immediately without waiting on server round-trips.
3. **Ease of Change:** Keeping clip persistence isolated behind `clips.ts` (`getUnpublishedClip`, `setUnpublishedClip`, `removeUnpublishedClip`) allows the team to swap the in-memory store for the FastAPI backend and add feed, likes, follows, and profile stories without rewriting the recording or upload UI.

## System Diagram

![Yappify System Diagram](./architecture.png)
