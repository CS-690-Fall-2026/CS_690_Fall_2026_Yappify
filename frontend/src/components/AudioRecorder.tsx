import React, { useState, useRef, useEffect } from "react";
import {
  startRecording,
  stopRecording,
  RecordingStatus,
  RecordedClip,
} from "../audio/recorder";
import {
  getCurrentRecordingClip,
  RecordingOutcomeUnknownError,
  RecordingSupersededError,
  saveRecordingClip,
} from "../data/clips";

type SaveState = "idle" | "saving" | "saved" | "not-saved";

/**
 * AudioRecorder Component
 *
 * Implements AC-01 (Story S-1):
 * Provides Record, Stop, and Playback controls for capturing audio clips.
 *
 * Final Milestone 5b: the current recording is loaded from the backend on
 * mount, and a completed recording is saved after Stop. Local playback starts
 * immediately and is kept if saving fails (OQ-11).
 */
export const AudioRecorder: React.FC = () => {
  const [status, setStatus] = useState<RecordingStatus>("idle");
  const [clip, setClip] = useState<RecordedClip | null>(null);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [saveState, setSaveState] = useState<SaveState>("idle");
  const [loadFailed, setLoadFailed] = useState(false);
  const [unconfirmed, setUnconfirmed] = useState<RecordingOutcomeUnknownError | null>(null);
  const [isCheckingSave, setIsCheckingSave] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  // Set once the user starts recording, so a late initial load never replaces it.
  const userActed = useRef(false);
  // Identifies the latest recording; replies for older recordings are ignored.
  const saveToken = useRef(0);

  useEffect(() => {
    return () => {
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl);
      }
    };
  }, [audioUrl]);

  // Initial load of the persisted recording (AM-10, INV-15).
  useEffect(() => {
    let cancelled = false;
    getCurrentRecordingClip()
      .then((saved) => {
        if (cancelled || userActed.current || !saved) return;
        setClip({ audio: saved.audio, durationSeconds: saved.durationSeconds, mimeType: saved.mimeType });
        setAudioUrl(URL.createObjectURL(saved.audio));
        setStatus("completed");
      })
      .catch(() => {
        if (!cancelled && !userActed.current) setLoadFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const saveRecording = (recordedClip: RecordedClip) => {
    const token = ++saveToken.current;
    setSaveState("saving");
    saveRecordingClip(recordedClip).then(
      (saved) => {
        if (token !== saveToken.current) return;
        setSaveState("saved");
        // The server-measured duration is authoritative (OQ-2).
        setClip((current) =>
          current && current.audio === recordedClip.audio
            ? { ...current, durationSeconds: saved.durationSeconds }
            : current,
        );
      },
      (err: unknown) => {
        if (err instanceof RecordingSupersededError) return;
        if (err instanceof RecordingOutcomeUnknownError) {
          // Shown even for an older recording: it blocks newer saves.
          setUnconfirmed(err);
          if (token === saveToken.current) setSaveState("idle");
          return;
        }
        if (token === saveToken.current) setSaveState("not-saved");
      },
    );
  };

  const handleRecord = async () => {
    userActed.current = true;
    setLoadFailed(false);
    try {
      setErrorMessage(null);
      await startRecording();
      setStatus("recording");
    } catch (err: unknown) {
      setStatus("error");
      setErrorMessage(err instanceof Error ? err.message : "Failed to record.");
    }
  };

  const handleStop = async () => {
    try {
      const recordedClip = await stopRecording();
      const url = URL.createObjectURL(recordedClip.audio);
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl);
      }
      setClip(recordedClip);
      setAudioUrl(url);
      setStatus("completed");
      saveRecording(recordedClip);
    } catch (err: unknown) {
      setStatus("error");
      setErrorMessage(err instanceof Error ? err.message : "Failed to stop recording.");
    }
  };

  const handlePlay = () => {
    if (audioRef.current) {
      audioRef.current.play();
    }
  };

  const handleCheckSave = async () => {
    if (!unconfirmed) return;
    setIsCheckingSave(true);
    try {
      await unconfirmed.check();
      setUnconfirmed(null);
    } catch (err: unknown) {
      setUnconfirmed(err instanceof RecordingOutcomeUnknownError ? err : unconfirmed);
    } finally {
      setIsCheckingSave(false);
    }
  };

  return (
    <div className="audio-recorder-container">
      <h2>Record an Audio Clip</h2>

      <div className="controls">
        <button
          type="button"
          onClick={handleRecord}
          disabled={status === "recording"}
        >
          Record
        </button>

        <button
          type="button"
          onClick={handleStop}
          disabled={status !== "recording"}
        >
          Stop
        </button>
      </div>

      {status === "recording" && <p className="status-indicator">Recording in progress...</p>}
      {errorMessage && <p className="error-message" role="alert">{errorMessage}</p>}
      {loadFailed && <p role="status">Saved recording could not be loaded.</p>}

      {status === "completed" && audioUrl && (
        <div className="playback-section">
          <h3>Playback</h3>
          <button type="button" onClick={handlePlay}>
            Play
          </button>
          <audio ref={audioRef} src={audioUrl} controls />
          {clip && (
            <p>Duration: {clip.durationSeconds.toFixed(1)}s</p>
          )}
          {saveState === "saving" && !unconfirmed && <p role="status">Saving recording…</p>}
          {saveState === "saving" && unconfirmed && (
            <p role="status">Not saved yet: waiting until the earlier recording is confirmed.</p>
          )}
          {saveState === "saved" && <p role="status">Recording saved.</p>}
          {saveState === "not-saved" && (
            <p role="status">Recording not saved. You can still play it here.</p>
          )}
        </div>
      )}

      {unconfirmed && (
        <div role="status">
          <p>
            We couldn't confirm whether a recording was saved. Newer recordings are not saved
            until it is confirmed.
          </p>
          <button type="button" onClick={handleCheckSave} disabled={isCheckingSave}>
            Check again
          </button>
        </div>
      )}
    </div>
  );
};
