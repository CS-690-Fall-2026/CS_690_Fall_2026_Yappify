import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  formatApiError,
  getTranscription,
  requestTranscription,
  type TranscriptionResponse,
} from "../data/api";

/** Poll every 2 s at first, backing off to 10 s, while a job is pending or processing. */
const FIRST_POLL_MS = 2000;
const MAX_POLL_MS = 10000;

interface TranscriptionPanelProps {
  clipId: string;
  /** Viewer's user id (sent as X-User-Id); null for guests. */
  viewerId: number | null;
  /** Only the clip owner may retry a failed transcription. */
  isOwner: boolean;
}

function isActive(status: TranscriptionResponse["status"]): boolean {
  return status === "pending" || status === "processing";
}

/**
 * S-11: the automatic (speech-to-text) transcription shown under a clip's player. It is kept separate
 * from the creator-entered transcript, which the clip card shows on its own.
 */
export function TranscriptionPanel({ clipId, viewerId, isOwner }: TranscriptionPanelProps): React.ReactElement | null {
  const [state, setState] = useState<TranscriptionResponse | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [copied, setCopied] = useState(false);
  const [pollKey, setPollKey] = useState(0);
  const copiedTimer = useRef<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    let timer: number | null = null;
    let delay = FIRST_POLL_MS;

    const load = async (): Promise<void> => {
      try {
        const next = await getTranscription(clipId, viewerId);
        if (cancelled) return;
        setState(next);
        setLoadError(null);
        if (isActive(next.status)) {
          timer = window.setTimeout(load, delay);
          delay = Math.min(delay * 2, MAX_POLL_MS);
        }
      } catch (err) {
        if (cancelled) return;
        setLoadError(formatApiError(err, "Transcription status is unavailable."));
      }
    };

    setState(null);
    setLoadError(null);
    void load();
    return () => {
      cancelled = true;
      if (timer !== null) window.clearTimeout(timer);
    };
  }, [clipId, viewerId, pollKey]);

  useEffect(
    () => () => {
      if (copiedTimer.current !== null) window.clearTimeout(copiedTimer.current);
    },
    [],
  );

  const handleCopy = useCallback(async () => {
    if (!state?.text) return;
    try {
      await navigator.clipboard.writeText(state.text);
      setCopied(true);
      if (copiedTimer.current !== null) window.clearTimeout(copiedTimer.current);
      copiedTimer.current = window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setLoadError("Could not copy to the clipboard.");
    }
  }, [state]);

  const handleRetry = useCallback(async () => {
    if (viewerId === null) return;
    setRetrying(true);
    try {
      setState(await requestTranscription(clipId, viewerId));
      setPollKey((key) => key + 1);
    } catch (err) {
      setLoadError(formatApiError(err, "Could not retry the transcription."));
    } finally {
      setRetrying(false);
    }
  }, [clipId, viewerId]);

  let body: React.ReactNode;
  if (state === null) {
    body = loadError ? null : <p className="transcription-status">Loading transcription…</p>;
  } else if (state.status === "disabled") {
    body = <p className="transcription-status">Automatic transcription is turned off on this server.</p>;
  } else if (state.status === "pending") {
    body = <p className="transcription-status">Transcription pending…</p>;
  } else if (state.status === "processing") {
    body = <p className="transcription-status">Transcribing…</p>;
  } else if (state.status === "failed") {
    body = (
      <div className="transcription-row">
        <p className="transcription-status transcription-failed">
          Transcription failed: {state.error?.message ?? "Unknown error."}
        </p>
        {isOwner && viewerId !== null && (
          <button type="button" className="btn btn-secondary btn-sm" disabled={retrying} onClick={handleRetry}>
            {retrying ? "Retrying…" : "Retry"}
          </button>
        )}
      </div>
    );
  } else if (state.noSpeech) {
    body = <p className="transcription-status">No speech detected.</p>;
  } else {
    body = (
      <>
        <p className="transcription-text">{state.text}</p>
        <div className="transcription-row">
          {state.language && <span className="transcription-language">Language: {state.language}</span>}
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopy}>
            {copied ? "Copied" : "Copy text"}
          </button>
        </div>
      </>
    );
  }

  return (
    <section
      className="transcription-panel"
      aria-label="Automatic transcription"
      data-slot="transcription"
      data-status={state?.status}
    >
      <h4 className="transcription-heading">Automatic transcription</h4>
      <div aria-live="polite">
        {body}
        {loadError && <p className="inline-error">{loadError}</p>}
      </div>
    </section>
  );
}
