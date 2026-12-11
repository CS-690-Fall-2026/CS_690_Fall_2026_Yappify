// Guest demo clip (docs/design/S-11.md follow-up): a bundled, playable sample so
// logged-out visitors can try playback before creating an account.
//
// The audio is a locally synthesized "oof" (src/assets/oof.wav, 1.1 s). It is a
// placeholder: the original Roblox death sound is copyrighted, so the file is
// generated and can be replaced without touching this component.
//
// The asset is imported rather than referenced from `public/`: a root-absolute
// URL such as `/audio/oof.wav` misses whenever the app is served under a base
// path (design-tool previews, sub-path deployments) and the player then reports
// a 0-second clip. A bundled import resolves against the configured base.

import React, { useRef, useState } from "react";
import oofUrl from "../assets/oof.wav";
import { formatDuration } from "../utils/formatDuration";

const DEMO_SRC = oofUrl;

export const GuestDemoClip: React.FC = () => {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [duration, setDuration] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);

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
          <h2 className="clip-title">oof</h2>
          <p className="muted">Demo clip — no account needed.</p>
        </div>
        <span className="badge">Demo</span>
      </div>

      {failed ? (
        <p className="inline-error" role="alert">
          The demo audio could not be loaded.
        </p>
      ) : (
        <audio
          ref={audioRef}
          controls
          preload="metadata"
          src={DEMO_SRC}
          onLoadedMetadata={(event) => setDuration(event.currentTarget.duration)}
          onError={() => setFailed(true)}
          onPlay={() => setPlaying(true)}
          onPause={() => setPlaying(false)}
          onEnded={() => setPlaying(false)}
        />
      )}

      <div className="action-row">
        <button type="button" className="btn btn-primary btn-sm" onClick={toggle} disabled={failed}>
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
