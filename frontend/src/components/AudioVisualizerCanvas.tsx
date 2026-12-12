import React, { useEffect, useRef } from "react";

export interface AudioVisualizerCanvasProps {
  audioElement: HTMLAudioElement | null;
  isPlaying: boolean;
  label?: string;
}

interface AudioGraph {
  ctx: AudioContext;
  analyser: AnalyserNode;
}

const elementGraphs = new WeakMap<HTMLAudioElement, AudioGraph>();

function getOrCreateAudioGraph(audioEl: HTMLAudioElement): AudioGraph | null {
  const existing = elementGraphs.get(audioEl);
  if (existing) return existing;

  const AudioCtx =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!AudioCtx) return null;

  try {
    const ctx = new AudioCtx();
    const source = ctx.createMediaElementSource(audioEl);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 128;
    analyser.smoothingTimeConstant = 0.82;
    source.connect(analyser);
    analyser.connect(ctx.destination);
    const graph = { ctx, analyser };
    elementGraphs.set(audioEl, graph);
    return graph;
  } catch {
    return null;
  }
}

export const AudioVisualizerCanvas: React.FC<AudioVisualizerCanvasProps> = ({
  audioElement,
  isPlaying,
  label = "Audio frequency visualizer",
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const graphRef = useRef<AudioGraph | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(240, Math.floor(rect.width * dpr));
      const height = Math.max(120, Math.floor(rect.height * dpr));
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
      }
    };
    resize();

    const observer =
      typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
    observer?.observe(canvas);
    return () => {
      observer?.disconnect();
    };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx2d = canvas.getContext("2d");
    if (!ctx2d) return;

    let rafId: number | null = null;
    let cancelled = false;

    if (isPlaying && audioElement) {
      const graph = getOrCreateAudioGraph(audioElement);
      graphRef.current = graph;
      if (graph && graph.ctx.state === "suspended") {
        void graph.ctx.resume().catch(() => undefined);
      }
    }

    const freqData = graphRef.current
      ? new Uint8Array(graphRef.current.analyser.frequencyBinCount)
      : null;
    const waveData = graphRef.current
      ? new Uint8Array(graphRef.current.analyser.fftSize)
      : null;

    const drawFrame = () => {
      if (cancelled) return;
      const width = canvas.width;
      const height = canvas.height;
      ctx2d.clearRect(0, 0, width, height);

      // Background gradient
      const bg = ctx2d.createLinearGradient(0, 0, 0, height);
      bg.addColorStop(0, "rgba(34, 27, 29, 0.92)");
      bg.addColorStop(1, "rgba(15, 12, 13, 0.96)");
      ctx2d.fillStyle = bg;
      ctx2d.fillRect(0, 0, width, height);

      const graph = graphRef.current;
      const bars = 36;
      const gap = Math.max(3, width * 0.008);
      const barWidth = Math.max(4, (width - gap * (bars + 1)) / bars);

      if (isPlaying && graph && freqData && waveData) {
        graph.analyser.getByteFrequencyData(freqData);
        graph.analyser.getByteTimeDomainData(waveData);
      }

      const barGrad = ctx2d.createLinearGradient(0, height, 0, 0);
      barGrad.addColorStop(0, "#ffd23f");
      barGrad.addColorStop(0.55, "#ff3b52");
      barGrad.addColorStop(1, "#ff5fc8");
      ctx2d.fillStyle = barGrad;

      for (let i = 0; i < bars; i++) {
        let ratio = 0.08 + 0.05 * Math.sin(i * 0.6);
        if (isPlaying && freqData) {
          const bin = Math.min(
            freqData.length - 1,
            Math.floor((i / bars) * (freqData.length * 0.75)),
          );
          ratio = Math.max(0.06, freqData[bin] / 255);
        }
        const barH = ratio * (height * 0.72);
        const x = gap + i * (barWidth + gap);
        const y = height - barH - height * 0.08;
        ctx2d.beginPath();
        ctx2d.roundRect(x, y, barWidth, barH, Math.min(6, barWidth / 2));
        ctx2d.fill();
      }

      // Waveform overlay
      ctx2d.beginPath();
      ctx2d.lineWidth = Math.max(1.5, width * 0.003);
      ctx2d.strokeStyle = "rgba(255, 248, 238, 0.72)";
      const midY = height * 0.42;

      if (isPlaying && waveData) {
        const slice = width / waveData.length;
        for (let i = 0; i < waveData.length; i++) {
          const v = (waveData[i] - 128) / 128;
          const x = i * slice;
          const y = midY + v * (height * 0.25);
          if (i === 0) ctx2d.moveTo(x, y);
          else ctx2d.lineTo(x, y);
        }
      } else {
        ctx2d.moveTo(0, midY);
        ctx2d.lineTo(width, midY);
      }
      ctx2d.stroke();

      if (isPlaying) {
        rafId = requestAnimationFrame(drawFrame);
      }
    };

    drawFrame();

    return () => {
      cancelled = true;
      if (rafId !== null) cancelAnimationFrame(rafId);
    };
  }, [audioElement, isPlaying]);

  return (
    <div className="visualizer-shell">
      <canvas
        ref={canvasRef}
        className="visualizer-canvas"
        aria-label={label}
        role="img"
      />
    </div>
  );
};
