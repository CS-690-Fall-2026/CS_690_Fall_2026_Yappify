// S-7 upload controls (docs/design/S-7.md decisions 11, 12, 13, 15;
// docs/plans/S-7-plan.md "UI integration", Task 4.6; Final Milestone 5b).
//
// Loads the persisted upload on mount, uploads through the backend, and
// renders the uploaded-audio display (Task 4.7). A rejected upload never
// replaces the clip on screen; an unknown outcome is reported as unconfirmed.

import React, { useEffect, useRef, useState } from "react";
import { UPLOAD_ACCEPT } from "../audio/constants";
import { uploadAudio, UploadError, UploadFailedError } from "../audio/upload";
import {
  getUnpublishedClip,
  PlaybackUnavailableError,
  removeUnpublishedClip,
  SaveOutcomeUnknownError,
  setUnpublishedClip,
  type UnpublishedClip,
  type UnpublishedClipMetadata,
} from "../data/clips";
import { formatDuration } from "../utils/formatDuration";
import { UploadedClipView } from "./UploadedClipView";

const FILE_INPUT_ID = "upload-audio-file";

type Pending =
  | { kind: "upload"; check: () => Promise<UnpublishedClip> }
  | { kind: "remove"; check: () => Promise<void> };

export const UploadClip: React.FC = () => {
  const [clip, setClip] = useState<UnpublishedClip | null>(null);
  // Saved upload whose audio bytes could not be downloaded.
  const [savedWithoutAudio, setSavedWithoutAudio] = useState<UnpublishedClipMetadata | null>(null);
  const [ownershipConfirmed, setOwnershipConfirmed] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [isChecking, setIsChecking] = useState(false);
  const [isRemoving, setIsRemoving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  // Set once the user changes the clip, so a late initial load never overwrites it.
  const userActed = useRef(false);

  const showClip = (next: UnpublishedClip | null) => {
    setClip(next);
    setSavedWithoutAudio(null);
  };

  const applyLoadError = (err: unknown) => {
    if (err instanceof PlaybackUnavailableError) {
      setClip(null);
      setSavedWithoutAudio(err.clip);
    } else {
      setError(new UploadFailedError().message);
    }
  };

  // Initial load of the persisted upload (AM-01).
  useEffect(() => {
    let cancelled = false;
    getUnpublishedClip()
      .then((loaded) => {
        if (!cancelled && !userActed.current) showClip(loaded);
      })
      .catch((err: unknown) => {
        if (!cancelled && !userActed.current) applyLoadError(err);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    const file = input.files?.[0];
    // Reset so selecting the same file again still fires `change`.
    input.value = "";

    // Cancelled selection: leave the clip and any message unchanged.
    if (!file) return;

    userActed.current = true;
    setError(null);
    setPending(null);
    setIsChecking(true);
    try {
      const result = await uploadAudio(file, { ownershipConfirmed });
      showClip(await setUnpublishedClip(result, file.name, { ownershipConfirmed }));
    } catch (err) {
      if (err instanceof PlaybackUnavailableError) {
        // Saved on the server, which replaced the previous upload.
        setClip(null);
        setSavedWithoutAudio(err.clip);
      } else if (err instanceof SaveOutcomeUnknownError) {
        // The last confirmed clip stays on screen; nothing is assumed.
        setPending({ kind: "upload", check: err.check as () => Promise<UnpublishedClip> });
      } else {
        // A rejected file leaves the existing clip in place (decisions 11, 12).
        setError(err instanceof UploadError ? err.message : new UploadFailedError().message);
      }
    } finally {
      setIsChecking(false);
    }
  };

  const handleRemove = async () => {
    userActed.current = true;
    setError(null);
    setPending(null);
    setIsRemoving(true);
    try {
      await removeUnpublishedClip();
      showClip(null);
    } catch (err) {
      if (err instanceof SaveOutcomeUnknownError) {
        setPending({ kind: "remove", check: err.check as () => Promise<void> });
      } else {
        setError(err instanceof UploadError ? err.message : new UploadFailedError().message);
      }
    } finally {
      setIsRemoving(false);
    }
  };

  const handleRetryAudio = async () => {
    setError(null);
    setIsChecking(true);
    try {
      showClip(await getUnpublishedClip());
    } catch (err) {
      applyLoadError(err);
    } finally {
      setIsChecking(false);
    }
  };

  const handleCheckAgain = async () => {
    if (!pending) return;
    setIsChecking(true);
    try {
      if (pending.kind === "upload") {
        showClip(await pending.check());
      } else {
        await pending.check();
        showClip(null);
      }
      setPending(null);
    } catch (err) {
      if (err instanceof SaveOutcomeUnknownError) {
        setPending(
          pending.kind === "upload"
            ? { kind: "upload", check: err.check as () => Promise<UnpublishedClip> }
            : { kind: "remove", check: err.check as () => Promise<void> },
        );
      } else if (err instanceof PlaybackUnavailableError) {
        setPending(null);
        setClip(null);
        setSavedWithoutAudio(err.clip);
      } else {
        setError(new UploadFailedError().message);
      }
    } finally {
      setIsChecking(false);
    }
  };

  const busy = isChecking || isRemoving;

  return (
    <section aria-labelledby="upload-heading">
      <h2 id="upload-heading">Upload an Audio Clip</h2>

      <label>
        <input
          type="checkbox"
          checked={ownershipConfirmed}
          disabled={isChecking}
          onChange={(event) => setOwnershipConfirmed(event.currentTarget.checked)}
        />
        I confirm that I own this audio or have permission to upload it
      </label>

      <div>
        <label htmlFor={FILE_INPUT_ID}>Choose audio file</label>
        <input
          id={FILE_INPUT_ID}
          type="file"
          accept={UPLOAD_ACCEPT}
          disabled={busy}
          onChange={handleFileChange}
        />
      </div>

      {isLoading && <p role="status">Loading saved clip…</p>}
      {isChecking && <p>Checking audio…</p>}

      {error && (
        <p className="error-message" role="alert" aria-live="assertive">
          {error}
        </p>
      )}

      {pending && (
        <div role="status">
          <p>
            {pending.kind === "upload"
              ? "We couldn't confirm whether your upload was saved."
              : "We couldn't confirm whether your clip was removed."}
          </p>
          <button type="button" onClick={handleCheckAgain} disabled={busy}>
            Check again
          </button>
        </div>
      )}

      {clip && <UploadedClipView clip={clip} onRemove={handleRemove} />}

      {!clip && savedWithoutAudio && (
        <div>
          <p>{savedWithoutAudio.fileName}</p>
          <p>Duration: {formatDuration(savedWithoutAudio.durationSeconds)}</p>
          <span>Unpublished</span>
          <p role="status">Your clip was saved, but its audio could not be loaded.</p>
          <button type="button" onClick={handleRetryAudio} disabled={busy}>
            Retry
          </button>
          <button type="button" onClick={handleRemove} disabled={busy}>
            Remove
          </button>
        </div>
      )}
    </section>
  );
};

export default UploadClip;
