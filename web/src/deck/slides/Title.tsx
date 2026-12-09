import { Reveal } from '../SlideKit';

const BARS = 72;
const TEAL = [2, 184, 204];
const IRIS = [99, 102, 241];
const LAVENDER = [139, 92, 246];

/** Teal, then iris, then lavender, then back to teal around the ring. */
function ringColor(t: number) {
  const stops = [TEAL, IRIS, LAVENDER, TEAL] as const;
  const scaled = t * 3;
  const k = Math.min(2, Math.floor(scaled));
  const a = stops[k] ?? TEAL;
  const b = stops[k + 1] ?? TEAL;
  const f = scaled - k;
  return `rgb(${[0, 1, 2].map((c) => Math.round((a[c] ?? 0) + ((b[c] ?? 0) - (a[c] ?? 0)) * f)).join(',')})`;
}

function RingBars() {
  return (
    <svg className="waveform" viewBox="-100 -100 200 200" aria-hidden="true">
      {Array.from({ length: BARS }, (_, i) => {
        const t = i / BARS;
        const wave = 0.55 + 0.45 * Math.sin(t * Math.PI * 6) * Math.cos(t * Math.PI * 2.5);
        return (
          <g key={i} transform={`rotate(${t * 360})`}>
            <line
              className="waveform__bar"
              x1="0"
              y1="-52"
              x2="0"
              y2={-52 - 34 * Math.abs(wave)}
              style={{ stroke: ringColor(t), animationDelay: `${-t * 3.2}s` }}
            />
          </g>
        );
      })}
    </svg>
  );
}

export function TitleSlide() {
  return (
    <div className="title">
      <div className="title__copy">
        <Reveal>
          <p className="slide__kicker mono">UW MSIS 510 · Fundamentals of Machine Learning</p>
        </Reveal>
        <Reveal i={1}>
          <h1 className="title__name">Sound alike, heard alike?</h1>
        </Reveal>
        <Reveal i={2}>
          <p className="title__tag">
            Beat Recommender: we taught a model to hear which songs sound alike, then asked who gets
            heard.
          </p>
        </Reveal>
        <Reveal i={3}>
          <p className="title__hint mono">Press Space or Enter to begin ↓</p>
        </Reveal>
      </div>
      <Reveal i={2} className="title__art">
        <RingBars />
      </Reveal>
    </div>
  );
}
