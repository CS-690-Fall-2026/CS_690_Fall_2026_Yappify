import React, { useCallback, useEffect, useRef, useState } from "react";
import { MAX_CLIP_DURATION, MAX_UPLOAD_BYTES, UPLOAD_ACCEPT } from "../audio/constants";
import { startRecording, stopRecording, type RecordingStatus } from "../audio/recorder";
import { uploadAudio, UploadError } from "../audio/upload";
import { blobToWavFile } from "../audio/wavEncode";
import { useAlerts } from "../context/AlertContext";
import { useAuth } from "../context/AuthContext";
import { formatApiError, uploadPublishedClip, type ClipResponse } from "../data/api";
import { formatDuration } from "../utils/formatDuration";
import { formatBytes, mergeDescriptionAndTags } from "../utils/tags";

export interface PublishClipFormProps {
  initialAudioFile?: File | null;
  onClearInitialAudio?: () => void;
  onUploaded?: (clip: ClipResponse) => void;
  onRequireAuth?: () => void;
}

type AudioSourceMode = "file" | "record";

export const PublishClipForm: React.FC<PublishClipFormProps> = ({
  initialAudioFile = null,
  onClearInitialAudio,
  onUploaded,
  onRequireAuth,
}) => {
  const { currentUser } = useAuth();
  const { showSuccess, showError } = useAlerts();

  const [sourceMode, setSourceMode] = useState<AudioSourceMode>("file");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [tagsInput, setTagsInput] = useState("");
  const [transcript, setTranscript] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [validatedDuration, setValidatedDuration] = useState<number | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  // S-7 decision 13 / INV-12: the user must confirm ownership before upload.
  const [ownershipConfirmed, setOwnershipConfirmed] = useState(false);

  const [recStatus, setRecStatus] = useState<RecordingStatus>("idle");
  const [recElapsed, setRecElapsed] = useState(0);
  const recTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const previewUrlRef = useRef<string | null>(null);
  const previewAudioRef = useRef<HTMLAudioElement | null>(null);
  previewUrlRef.current = previewUrl;

  useEffect(() => {
    return () => {
      if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
      if (recTimerRef.current) clearInterval(recTimerRef.current);
    };
  }, []);

  const clearSelectedFile = useCallback(() => {
    setSelectedFile(null);
    setValidatedDuration(null);
    if (previewUrlRef.current) {
      URL.revokeObjectURL(previewUrlRef.current);
      previewUrlRef.current = null;
    }
    setPreviewUrl(null);
    onClearInitialAudio?.();
  }, [onClearInitialAudio]);

  const handleFileSelected = useCallback(
    // A recording is the user's own audio (S-1, VR-02), so the S-7 ownership
    // confirmation (d13) does not apply to it; selected files must be confirmed.
    async (file: File | undefined, confirmedOverride?: boolean) => {
      setValidationError(null);
      if (!file) return;

      setIsValidating(true);
      try {
        const checked = await uploadAudio(file, {
          ownershipConfirmed: confirmedOverride ?? ownershipConfirmed,
        });
        if (previewUrlRef.current) URL.revokeObjectURL(previewUrlRef.current);
        const url = URL.createObjectURL(file);
        previewUrlRef.current = url;
        setSelectedFile(file);
        setValidatedDuration(checked.durationSeconds);
        setPreviewUrl(url);
        setTitle((prev) => (prev.trim() ? prev : file.name.replace(/\.[^.]+$/, "")));
      } catch (err) {
        clearSelectedFile();
        const message =
          err instanceof UploadError
            ? err.message
            : "This audio file could not be loaded or has an unsupported format.";
        setValidationError(message);
        showError(message);
      } finally {
        setIsValidating(false);
      }
    },
    [clearSelectedFile, ownershipConfirmed, showError],
  );

  useEffect(() => {
    if (initialAudioFile) {
      setSourceMode("record");
      void handleFileSelected(initialAudioFile);
    }
  }, [handleFileSelected, initialAudioFile]);

  const handleStopRecording = useCallback(async () => {
    if (recTimerRef.current) {
      clearInterval(recTimerRef.current);
      recTimerRef.current = null;
    }
    setIsValidating(true);
    setValidationError(null);
    try {
      const recorded = await stopRecording();
      setRecStatus("completed");
      if (recorded.durationSeconds > MAX_CLIP_DURATION) {
        const msg = "Audio clips must be 60 seconds or shorter.";
        setValidationError(msg);
        showError(msg);
        return;
      }
      const wavFile = await blobToWavFile(recorded.audio, "recording.wav");
      await handleFileSelected(wavFile, true);
    } catch (err) {
      setRecStatus("error");
      const msg =
        err instanceof Error ? err.message : "Could not process recorded audio.";
      setValidationError(msg);
      showError(msg);
    } finally {
      setIsValidating(false);
    }
  }, [handleFileSelected, showError]);

  const handleStartRecording = async () => {
    setValidationError(null);
    clearSelectedFile();
    try {
      await startRecording();
      setRecStatus("recording");
      setRecElapsed(0);
      const startedAt = Date.now();
      if (recTimerRef.current) clearInterval(recTimerRef.current);
      recTimerRef.current = setInterval(() => {
        const elapsed = (Date.now() - startedAt) / 1000;
        setRecElapsed(elapsed);
        if (elapsed >= MAX_CLIP_DURATION) {
          void handleStopRecording();
        }
      }, 200);
    } catch (err) {
      setRecStatus("error");
      const msg = err instanceof Error ? err.message : "Failed to start recording.";
      setValidationError(msg);
      showError(msg);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentUser) {
      showError("Sign in to upload and publish clips.");
      onRequireAuth?.();
      return;
    }
    const cleanTitle = title.trim();
    if (!cleanTitle) {
      const msg = "Please enter a clip title.";
      setValidationError(msg);
      showError(msg);
      return;
    }
    if (sourceMode === "file" && !ownershipConfirmed) {
      const msg = "Please confirm that you own this audio or have permission to upload it.";
      setValidationError(msg);
      showError(msg);
      return;
    }
    if (!selectedFile || validatedDuration === null) {
      const msg =
        "Please select or record a valid audio clip (MP3, WAV, or M4A, 60s or shorter).";
      setValidationError(msg);
      showError(msg);
      return;
    }
    if (validatedDuration > MAX_CLIP_DURATION) {
      const msg = "Audio clips must be 60 seconds or shorter.";
      setValidationError(msg);
      showError(msg);
      return;
    }

    setValidationError(null);
    setIsUploading(true);
    try {
      const mergedDescription = mergeDescriptionAndTags(description, tagsInput);
      const created = await uploadPublishedClip(
        {
          file: selectedFile,
          title: cleanTitle,
          description: mergedDescription,
          transcript: transcript.trim() || undefined,
        },
        currentUser.id,
      );
      showSuccess(`Uploaded "${created.title}" (${formatDuration(created.durationSeconds)})!`);
      setTitle("");
      setDescription("");
      setTagsInput("");
      setTranscript("");
      setRecStatus("idle");
      clearSelectedFile();
      onUploaded?.(created);
    } catch (err) {
      const message = formatApiError(err, "Upload failed. Please try again.");
      setValidationError(message);
      showError(message);
    } finally {
      setIsUploading(false);
    }
  };

  const busy = isValidating || isUploading || recStatus === "recording";

  return (
    <section className="panel" aria-labelledby="publish-clip-heading">
      <div className="panel-header">
        <div>
          <h2 id="publish-clip-heading">Upload & Publish Clip</h2>
          <p className="muted">
            Select an audio file (MP3, WAV, M4A) or record directly · Max duration:{" "}
            {MAX_CLIP_DURATION}s · Max size: {formatBytes(MAX_UPLOAD_BYTES)}
          </p>
        </div>
        {!currentUser && (
          <button type="button" className="btn btn-primary" onClick={onRequireAuth}>
            Sign In to Upload
          </button>
        )}
      </div>

      <div className="segmented-control" role="tablist" aria-label="Audio source">
        <button
          type="button"
          role="tab"
          aria-selected={sourceMode === "file"}
          className={`seg-btn ${sourceMode === "file" ? "active" : ""}`}
          disabled={recStatus === "recording" || isUploading}
          onClick={() => setSourceMode("file")}
        >
          Select File
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={sourceMode === "record"}
          className={`seg-btn ${sourceMode === "record" ? "active" : ""}`}
          disabled={recStatus === "recording" || isUploading}
          onClick={() => setSourceMode("record")}
        >
          Record Audio
        </button>
      </div>

      <form className="stack-form" onSubmit={handleSubmit}>
        <label className="field">
          <span>Title *</span>
          <input
            type="text"
            required
            maxLength={200}
            placeholder="Give your audio clip a catchy title"
            value={title}
            disabled={isUploading}
            onChange={(e) => setTitle(e.currentTarget.value)}
          />
        </label>

        <div className="form-grid">
          <label className="field">
            <span>Description (supports #tags)</span>
            <textarea
              rows={3}
              maxLength={2000}
              placeholder="Describe what listeners will hear, or include #tags..."
              value={description}
              disabled={isUploading}
              onChange={(e) => setDescription(e.currentTarget.value)}
            />
          </label>
          <label className="field">
            <span>Tags (optional, comma or space separated)</span>
            <input
              type="text"
              placeholder="e.g. music, podcast, lofi"
              value={tagsInput}
              disabled={isUploading}
              onChange={(e) => setTagsInput(e.currentTarget.value)}
            />
            <span className="field-hint">Saved as searchable #tags in the clip description.</span>
          </label>
        </div>

        <label className="field">
          <span>Transcript (optional)</span>
          <textarea
            rows={4}
            maxLength={20000}
            placeholder="Add an optional transcript for accessibility and reading along..."
            value={transcript}
            disabled={isUploading}
            onChange={(e) => setTranscript(e.currentTarget.value)}
          />
        </label>

        <div className="upload-dropzone">
          {sourceMode === "file" ? (
            <>
              <label className="field field-checkbox">
                <input
                  type="checkbox"
                  checked={ownershipConfirmed}
                  disabled={busy}
                  onChange={(e) => setOwnershipConfirmed(e.currentTarget.checked)}
                />
                <span className="field-checkbox-text">
                  I confirm that I own this audio or have permission to upload it
                </span>
              </label>
              <label htmlFor="publish-audio-file" className="upload-file-label">
                Select audio file (MP3, WAV, M4A)
              </label>
              <input
                id="publish-audio-file"
                type="file"
                accept={UPLOAD_ACCEPT}
                disabled={busy || !ownershipConfirmed}
                onChange={(e) => {
                  const file = e.currentTarget.files?.[0];
                  e.currentTarget.value = "";
                  void handleFileSelected(file);
                }}
              />
              {!ownershipConfirmed && (
                <span className="field-hint">
                  Confirm ownership above to choose a file.
                </span>
              )}
            </>
          ) : (
            <div className="record-publish-controls">
              <div className="action-row">
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={recStatus === "recording" || isUploading || isValidating}
                  onClick={() => void handleStartRecording()}
                >
                  Start Recording
                </button>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  disabled={recStatus !== "recording"}
                  onClick={() => void handleStopRecording()}
                >
                  Stop Recording
                </button>
                {recStatus === "recording" && (
                  <span className="muted" role="status">
                    Recording… {formatDuration(recElapsed)} / 1:00
                  </span>
                )}
              </div>
              <span className="field-hint">
                Recordings are automatically converted to WAV and checked against the 60s limit.
              </span>
            </div>
          )}

          {isValidating && (
            <p className="muted" role="status">
              Checking audio format & 60s duration limit…
            </p>
          )}

          {selectedFile && validatedDuration !== null && previewUrl && (
            <div className="selected-preview">
              <div className="selected-preview-meta">
                <strong>{selectedFile.name}</strong>
                <span>
                  {formatDuration(validatedDuration)} · {formatBytes(selectedFile.size)}
                </span>
              </div>
              <audio ref={previewAudioRef} controls preload="metadata" src={previewUrl} />
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => {
                  const el = previewAudioRef.current;
                  if (!el) return;
                  if (el.paused) void el.play();
                  else el.pause();
                }}
              >
                Play
              </button>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={busy}
                onClick={clearSelectedFile}
              >
                Clear audio
              </button>
            </div>
          )}
        </div>

        {validationError && (
          <p className="inline-error" role="alert">
            {validationError}
          </p>
        )}

        <div className="action-row">
          <button
            type="submit"
            className="btn btn-primary"
            disabled={
              busy ||
              !selectedFile ||
              validatedDuration === null ||
              (sourceMode === "file" && !ownershipConfirmed)
            }
          >
            {isUploading ? "Uploading clip…" : "Publish Clip"}
          </button>
        </div>
      </form>
    </section>
  );
};
