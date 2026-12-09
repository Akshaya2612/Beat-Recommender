import { m } from 'motion/react';
import { Reveal, SlideFrame, useSlide } from '../SlideKit';

const TEAL = '#02b8cc';
const IRIS = '#6366f1';
const LAVENDER = '#8b5cf6';
const SLICE_COLORS = [TEAL, IRIS, LAVENDER];

/** Small repeatable pseudo-random numbers, so the picture is the same on every visit. */
function rng(seed: number) {
  let s = seed;
  return () => {
    s = (s * 16807) % 2147483647;
    return s / 2147483647;
  };
}

const WAVE = Array.from(
  { length: 30 },
  (_, i) => 6 + 34 * Math.abs(Math.sin(i * 0.55) * Math.cos(i * 0.21)),
);

/** One vector drawn as a column of cells whose brightness stands for the values. */
function VectorColumn({
  x,
  cells,
  color,
  seed,
}: {
  x: number;
  cells: number;
  color: string;
  seed: number;
}) {
  const rand = rng(seed);
  return (
    <>
      {Array.from({ length: cells }, (_, i) => (
        <rect
          key={i}
          x={x}
          y={36 + i * 7.5}
          width="11"
          height="5.5"
          rx="1.5"
          fill={color}
          opacity={0.2 + rand() * 0.8}
        />
      ))}
    </>
  );
}

const CLOUD = (() => {
  const rand = rng(11);
  return Array.from({ length: 46 }, () => ({ x: 640 + rand() * 240, y: 24 + rand() * 112 }));
})();
const QUERY = { x: 760, y: 80 };
const NEAREST = CLOUD.map((p, i) => ({ ...p, i, d: Math.hypot(p.x - QUERY.x, p.y - QUERY.y) }))
  .sort((a, b) => a.d - b.d)
  .slice(0, 8);
const NEAR_IDS = new Set(NEAREST.map((p) => p.i));

/** Audio, then three slices, then vectors, then the head, then the nearest songs. */
function SignalPath() {
  const { active } = useSlide();
  const show = (delay: number) => ({
    initial: false as const,
    animate: active ? { opacity: 1 } : { opacity: 0 },
    transition: { delay, duration: 0.5 },
  });
  return (
    <svg
      className="signal"
      viewBox="0 0 900 160"
      role="img"
      aria-label="Audio is cut into three slices, each becomes a vector, a head blends them, and the nearest songs are returned"
    >
      <m.g {...show(0.3)}>
        {WAVE.map((h, i) => (
          <rect
            key={i}
            x={10 + i * 5.6}
            y={80 - h / 2}
            width="3"
            height={h}
            rx="1.5"
            fill="#d0d6e0"
            opacity="0.75"
          />
        ))}
      </m.g>
      {SLICE_COLORS.map((c, i) => (
        <m.rect
          key={c}
          x={8 + i * 56}
          y="30"
          width="56"
          height="100"
          rx="8"
          fill={c}
          fillOpacity="0.12"
          stroke={c}
          {...show(0.6 + i * 0.25)}
        />
      ))}
      <m.path d="M186 80h28m-6-6 6 6-6 6" className="signal__arrow" {...show(1.2)} />
      <m.g {...show(1.4)}>
        {SLICE_COLORS.map((c, i) => (
          <VectorColumn key={c} x={236 + i * 36} cells={11} color={c} seed={5 + i} />
        ))}
      </m.g>
      <m.path d="M356 80h28m-6-6 6 6-6 6" className="signal__arrow" {...show(1.7)} />
      <m.g {...show(1.9)}>
        <rect x="398" y="48" width="84" height="64" rx="12" fill="#161718" stroke="#6366f1" />
        <text x="440" y="86" textAnchor="middle" className="signal__box">
          head
        </text>
        <VectorColumn x={512} cells={8} color={LAVENDER} seed={21} />
      </m.g>
      <m.path d="M542 80h60m-6-6 6 6-6 6" className="signal__arrow" {...show(2.2)} />
      <m.g {...show(2.4)}>
        {CLOUD.map((p, i) => (
          <circle
            key={i}
            cx={p.x}
            cy={p.y}
            r={NEAR_IDS.has(i) ? 4 : 2.5}
            fill={NEAR_IDS.has(i) ? TEAL : '#383b3f'}
          />
        ))}
        {NEAREST.map((p) => (
          <line
            key={p.i}
            x1={QUERY.x}
            y1={QUERY.y}
            x2={p.x}
            y2={p.y}
            stroke={TEAL}
            strokeOpacity="0.7"
          />
        ))}
        <circle cx={QUERY.x} cy={QUERY.y} r="6" fill="#fff" />
      </m.g>
      <g className="signal__labels">
        <text x="98" y="152" textAnchor="middle">
          audio
        </text>
        <text x="288" y="152" textAnchor="middle">
          3 slices · 768-d
        </text>
        <text x="470" y="152" textAnchor="middle">
          head · 128-d
        </text>
        <text x="760" y="152" textAnchor="middle">
          nearest songs
        </text>
      </g>
    </svg>
  );
}

const STEPS = [
  ['Record or upload', '4 to 30 seconds, any common format'],
  ['Slice', 'three 10-second windows'],
  ['MERT encoder', '768 numbers per slice, open weights'],
  ['Groove head', '768 to 512 to 128, trained on song pairs'],
  ['Tempo re-rank', 'among the 50 closest, favour your tempo (the slider)'],
  ['Nearest songs', 'top 10 of 273,676, with each song’s BPM'],
];

export function ModelSlide() {
  return (
    <SlideFrame
      kicker="Part 1 · Put together"
      title="Part 1’s answer: from a few seconds of audio to ten songs that sound alike"
      lede="The Hugging Face Space runs the same encoder that built the catalog. If song recognition (AudD) names your song, its stored vectors are used and it is never recommended back."
      layout="stack"
    >
      <div className="model">
        <Reveal i={3} className="panel signalpanel">
          <SignalPath />
        </Reveal>
        <div className="model__steps">
          {STEPS.map(([name, text], i) => (
            <Reveal key={name} i={4 + i} className="model__step">
              <span className="model__n mono">{i + 1}</span>
              <strong>{name}</strong>
              <span className="model__text">{text}</span>
            </Reveal>
          ))}
        </div>
        <Reveal i={10} className="panel blend">
          <h3 className="panel__title">One slider: how much tempo matters</h3>
          <div className="blend__track" aria-hidden="true">
            <span className="blend__end">Sound only</span>
            <span className="blend__rail">
              <span className="blend__thumb" />
            </span>
            <span className="blend__end">Match tempo</span>
          </div>
          <p className="panel__text">
            Left: the closest-sounding songs, whatever their tempo. Right: among those, songs at
            your clip’s tempo (or half or double time) move up. It starts at the weight picked on
            validation songs, never on the test set.
          </p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
