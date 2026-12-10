import { useEffect, useRef, type RefObject } from 'react';
import './Visualizer.css';

export type VisualizerMode = 'idle' | 'listening' | 'thinking';

interface VisualizerProps {
  mode: VisualizerMode;
  /** Live frequency data (0-255 per bin) from the recorder. Read every frame, never rendered. */
  levelsRef: RefObject<Uint8Array | null>;
  /** Play the one-off entrance (ring expands, a ripple runs around it) when this mounts. */
  intro?: boolean;
}

type Rgb = readonly [number, number, number];

const BARS = 84;
const LEVEL_BINS = 40; // low-to-mid frequencies carry the music; the top bins are mostly empty
const INTRO_SECONDS = 2;
/** Signal Teal, Iris Violet, Lavender (the style guide's accents), then teal again to loop. */
const PALETTE: readonly Rgb[] = [
  [2, 184, 204],
  [99, 102, 241],
  [139, 92, 246],
  [2, 184, 204],
];
const WHITE: Rgb = [255, 255, 255];

const clamp01 = (x: number) => Math.min(1, Math.max(0, x));
const easeOut = (x: number) => 1 - (1 - clamp01(x)) ** 3;

function mix(a: Rgb, b: Rgb, t: number): Rgb {
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}

function paletteAt(position: number): Rgb {
  const scaled = (((position % 1) + 1) % 1) * (PALETTE.length - 1);
  const index = Math.floor(scaled);
  return mix(PALETTE[index] ?? WHITE, PALETTE[index + 1] ?? WHITE, scaled - index);
}

/** Distance (in bars) from bar `i` to the head of the thinking sweep. */
function sweepGap(i: number, seconds: number): number {
  const gap = Math.abs(i - ((seconds * 0.55) % 1) * BARS);
  return Math.min(gap, BARS - gap);
}

/** Target height (0-1) of one bar for the current mode. */
function targetHeight(
  mode: VisualizerMode,
  i: number,
  seconds: number,
  levels: Uint8Array | null,
  reduced: boolean,
): number {
  if (mode === 'listening' && levels) {
    const mirrored = i < BARS / 2 ? i : BARS - 1 - i;
    const raw = (levels[Math.floor((mirrored / (BARS / 2)) * LEVEL_BINS)] ?? 0) / 255;
    return 0.06 + Math.min(1, raw * 1.25) ** 1.3 * 0.94;
  }
  if (reduced) return 0.1;
  if (mode === 'thinking') {
    const gap = sweepGap(i, seconds);
    return 0.12 + 0.7 * Math.exp(-(gap * gap) / (2 * 6 * 6));
  }
  return 0.12 + 0.07 * Math.sin(seconds * 0.9 + i * 0.35);
}

export function Visualizer({ mode, levelsRef, intro = false }: VisualizerProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const modeRef = useRef(mode);
  useEffect(() => {
    modeRef.current = mode;
  });

  useEffect(() => {
    const wrap = wrapRef.current;
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!wrap || !canvas || !context) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const heights = new Float32Array(BARS).fill(0.1);
    let size = 0;
    let startedAt: number | null = null;

    const resize = () => {
      const ratio = window.devicePixelRatio || 1;
      size = canvas.clientWidth;
      canvas.width = Math.round(size * ratio);
      canvas.height = Math.round(size * ratio);
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
    };
    const observer = new ResizeObserver(resize);
    observer.observe(canvas);
    resize();

    let frame = 0;
    const draw = (now: number) => {
      startedAt ??= now;
      const seconds = now / 1000;
      const introTime = intro && !reduced ? (now - startedAt) / 1000 : INTRO_SECONDS;
      const entering = introTime < INTRO_SECONDS;
      const currentMode = modeRef.current;
      const levels = levelsRef.current;

      const center = size / 2;
      const innerRadius = size * 0.3 * (entering ? 0.55 + 0.45 * easeOut(introTime / 1.2) : 1);
      const maxLength = size * 0.19;
      let energy = 0;

      context.clearRect(0, 0, size, size);
      context.lineCap = 'round';
      context.lineWidth = Math.max(2, size * 0.011);

      for (let i = 0; i < BARS; i++) {
        let target = targetHeight(currentMode, i, seconds, levels, reduced);
        let visibility = 1;
        if (entering) {
          // Bars rise one after another while a bright ripple runs once around the ring.
          visibility = easeOut((introTime - i * 0.012) / 0.7);
          const ripple = Math.abs(i - (introTime / 1.4) * BARS);
          target = (target + 0.55 * Math.exp(-(ripple * ripple) / (2 * 5 * 5))) * visibility;
        }
        const previous = heights[i] ?? target;
        const next = previous + (target - previous) * 0.2;
        heights[i] = next;
        energy += next;

        let color = paletteAt(i / BARS + seconds * 0.04);
        if (currentMode === 'listening') color = mix(color, WHITE, next * 0.35);
        if (currentMode === 'thinking') {
          const gap = sweepGap(i, seconds);
          color = mix(color, WHITE, 0.85 * Math.exp(-(gap * gap) / (2 * 4 * 4)));
        }
        const alpha =
          clamp01(currentMode === 'idle' ? 0.4 + next * 1.2 : 0.3 + next * 0.7) * visibility;
        const rgb = `${String(Math.round(color[0]))} ${String(Math.round(color[1]))} ${String(Math.round(color[2]))}`;

        context.strokeStyle = `rgb(${rgb} / ${alpha.toFixed(2)})`;
        context.shadowColor = `rgb(${rgb} / 0.8)`;
        context.shadowBlur = currentMode === 'idle' ? 0 : size * 0.03;

        const angle = (i / BARS) * Math.PI * 2 - Math.PI / 2;
        const to = innerRadius + 3 + next * maxLength;
        context.beginPath();
        context.moveTo(
          center + Math.cos(angle) * innerRadius,
          center + Math.sin(angle) * innerRadius,
        );
        context.lineTo(center + Math.cos(angle) * to, center + Math.sin(angle) * to);
        context.stroke();
      }

      // The glow behind the ring follows the overall loudness through a CSS variable.
      wrap.style.setProperty('--level', clamp01((energy / BARS) * 1.7).toFixed(3));
      frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [levelsRef, intro]);

  return (
    <div ref={wrapRef} className={`visualizer visualizer--${mode}`} aria-hidden="true">
      <div className="visualizer__glow" />
      <canvas ref={canvasRef} className="visualizer__canvas" />
    </div>
  );
}
