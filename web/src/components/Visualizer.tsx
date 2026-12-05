import { useEffect, useRef, type RefObject } from 'react';
import './Visualizer.css';

export type VisualizerMode = 'idle' | 'listening' | 'thinking';

interface VisualizerProps {
  mode: VisualizerMode;
  /** Live frequency data (0-255 per bin) from the recorder. Read every frame, never rendered. */
  levelsRef: RefObject<Uint8Array | null>;
}

const BARS = 72;
const LEVEL_BINS = 40; // low-to-mid frequencies carry the music; the top bins are mostly empty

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
    const head = ((seconds * 0.55) % 1) * BARS;
    const gap = Math.abs(i - head);
    const distance = Math.min(gap, BARS - gap);
    return 0.1 + 0.62 * Math.exp(-(distance * distance) / (2 * 6 * 6));
  }
  return 0.1 + 0.05 * Math.sin(seconds * 0.9 + i * 0.35);
}

/** Alpha of one bar: the thinking sweep lights bars near its head, the rest stay dim. */
function barAlpha(mode: VisualizerMode, height: number): number {
  if (mode === 'idle') return 0.35 + height * 1.2;
  return 0.25 + Math.min(1, height) * 0.75;
}

export function Visualizer({ mode, levelsRef }: VisualizerProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const modeRef = useRef(mode);
  useEffect(() => {
    modeRef.current = mode;
  });

  useEffect(() => {
    const canvas = canvasRef.current;
    const context = canvas?.getContext('2d');
    if (!canvas || !context) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const heights = new Float32Array(BARS).fill(0.1);
    let size = 0;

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
      const seconds = now / 1000;
      const currentMode = modeRef.current;
      const levels = levelsRef.current;
      const center = size / 2;
      const innerRadius = size * 0.3;
      const maxLength = size * 0.19;

      context.clearRect(0, 0, size, size);
      context.lineCap = 'round';
      context.lineWidth = Math.max(2, size * 0.011);

      for (let i = 0; i < BARS; i++) {
        const target = targetHeight(currentMode, i, seconds, levels, reduced);
        const next = (heights[i] ?? target) + (target - (heights[i] ?? target)) * 0.2;
        heights[i] = next;

        const angle = (i / BARS) * Math.PI * 2 - Math.PI / 2;
        const from = innerRadius;
        const to = innerRadius + 3 + next * maxLength;
        context.strokeStyle =
          currentMode === 'idle'
            ? `rgba(138, 143, 152, ${String(barAlpha(currentMode, next))})`
            : `rgba(255, 255, 255, ${String(barAlpha(currentMode, next))})`;
        context.beginPath();
        context.moveTo(center + Math.cos(angle) * from, center + Math.sin(angle) * from);
        context.lineTo(center + Math.cos(angle) * to, center + Math.sin(angle) * to);
        context.stroke();
      }
      frame = requestAnimationFrame(draw);
    };
    frame = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
    };
  }, [levelsRef]);

  return <canvas ref={canvasRef} className="visualizer" aria-hidden="true" />;
}
