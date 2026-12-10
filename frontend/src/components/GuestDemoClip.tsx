// Guest demo clip (docs/design/S-11.md follow-up): a bundled, playable sample so
// logged-out visitors can try playback before creating an account.
//
// The audio is a locally synthesized "oof" (public/audio/oof.wav). It is a
// placeholder: the original Roblox death sound is copyrighted, so the file is
// generated and can be replaced without touching this component.

import React, { useRef, useState } from "react";
import { formatDuration } from "../utils/formatDuration";

const DEMO_SRC = "/audio/oof.wav";

export const GuestDemoClip: React.FC = () => {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [duration, setDuration] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);

  const toggle = () => {
    const element = audioRef.current;
    if (!element) return;
    if (element.paused) void element.play();
    else element.pause();
  };

  return (
    <article className="clip-card demo-clip" data-testid="guest-demo-clip">
      <div className="clip-card-header">
        <div>
          <h2 className="clip-title">Death sound (oof)</h2>
          <p className="muted">Demo clip — no account needed.</p>
        </div>
        <span className="badge">Demo</span>
      </div>

      <audio
        ref={audioRef}
        controls
        preload="metadata"
        src={DEMO_SRC}
        onLoadedMetadata={(event) => setDuration(event.currentTarget.duration)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
      />

      <div className="action-row">
        <button type="button" className="btn btn-primary btn-sm" onClick={toggle}>
          {playing ? "Pause demo" : "Play demo"}
        </button>
        <span className="clip-time muted">
          {duration === null ? "0:00" : formatDuration(duration)}
        </span>
      </div>

      <p className="muted">
        Sign in to publish, like and comment. This sample is here so you can try playback first.
      </p>
    </article>
  );
};

export default GuestDemoClip;
