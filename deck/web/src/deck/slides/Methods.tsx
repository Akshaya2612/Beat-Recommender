import { m } from 'motion/react';
import { Reveal, SlideFrame, useSlide } from '../SlideKit';
import {
  catalog,
  genreAgreementBy,
  hitPopulation,
  phoneMedianRank,
  sameArtist,
  tempoVsMidi,
  trainingCurves,
} from '../stats';

const pct = (v: number) => `${Math.round(v * 100)}%`;
const n = (v: number) => v.toLocaleString('en-US');
const GENRE = 'var(--chart-1)';
const TEMPO = 'var(--chart-3)';

/**
 * Validation genre and tempo agreement per epoch, drawn as the gain since epoch 1 so the small
 * changes are visible: two small line charts, head v1 then head v2.
 */
function TrainingCurves() {
  const { active, visit } = useSlide();
  const W = 130;
  const H = 70;
  const lo = -0.01;
  const hi = 0.09;
  const y = (v: number) => 6 + (H - 12) * (1 - (v - lo) / (hi - lo));
  const path = (vals: readonly number[]) =>
    vals
      .map((v, i) => {
        const x = 6 + (i * (W - 12)) / (vals.length - 1);
        return `${i ? 'L' : 'M'}${x.toFixed(1)},${y(v - (vals[0] ?? 0)).toFixed(1)}`;
      })
      .join(' ');
  const panels = [
    ['Head v1', trainingCurves.v1],
    ['Head v2', trainingCurves.v2],
  ] as const;
  return (
    <div className="methods__curvebox">
      <svg
        className="methods__curves"
        viewBox={`0 0 ${2 * W + 14} ${H + 18}`}
        role="img"
        aria-label="Gain in validation scores since the first training epoch. Head v1: tempo agreement climbs from 0.77 to 0.85 while genre agreement stays at 0.36. Head v2: genre climbs from 0.43 to 0.48 while tempo stays at 0.31."
      >
        {panels.map(([label, curve], p) => (
          <g key={label} transform={`translate(${p * (W + 14)},0)`}>
            <rect x="0" y="0" width={W} height={H} rx="6" fill="rgb(255 255 255 / 4%)" />
            <line
              x1="6"
              x2={W - 6}
              y1={y(0)}
              y2={y(0)}
              stroke="rgb(255 255 255 / 14%)"
              strokeDasharray="3 3"
            />
            {(
              [
                [curve.tempo, TEMPO],
                [curve.genre, GENRE],
              ] as const
            ).map(([vals, color]) => (
              <m.path
                key={`${color}-${visit}`}
                d={path(vals)}
                fill="none"
                stroke={color}
                strokeWidth="2.2"
                strokeLinecap="round"
                initial={{ pathLength: 0 }}
                animate={{ pathLength: active ? 1 : 0 }}
                transition={{ delay: 0.8 + p * 0.6, duration: 1.1 }}
              />
            ))}
            <text x={W / 2} y={H + 15} textAnchor="middle" className="methods__curvelabel">
              {label}
            </text>
          </g>
        ))}
      </svg>
      <ul className="legend">
        <li>
          <i style={{ background: TEMPO }} />
          Same tempo
        </li>
        <li>
          <i style={{ background: GENRE }} />
          Same genre
        </li>
      </ul>
    </div>
  );
}

interface Check {
  trap: string;
  method: string;
  value?: string;
  caption: string;
  tone: 'teal' | 'lavender' | 'iris' | 'lime' | 'fog' | 'coral';
}

const sound = hitPopulation.find((r) => r.features.startsWith('Sound ('))?.['All songs'] ?? 0;
const artist =
  hitPopulation.find((r) => r.features === 'Artist popularity only')?.['All songs'] ?? 0;

const CHECKS: Check[] = [
  {
    trap: 'It just memorises artists',
    method: `Split by artist: ${n(catalog.train)} / ${n(catalog.validation)} / ${n(catalog.test)} songs. Choices made on validation, test read once.`,
    value: pct(sameArtist.final),
    caption: `of a test song’s top 10 are by its own artist, one the model never heard (frozen MERT ${pct(sameArtist.frozen)}, Spotify’s features under 1%)`,
    tone: 'teal',
  },
  {
    trap: 'It cheats with tempo',
    method: 'Contrastive head (InfoNCE) on song pairs; v2 batches grouped by tempo.',
    caption: 'Gain since epoch 1. v1: tempo +0.08, genre flat. v2: genre +0.05, tempo flat.',
    tone: 'lavender',
  },
  {
    trap: 'It only works on clean audio',
    method: 'Augmentation: noisy, room-echo and phone copies paired with the clean song.',
    value: `#${n(phoneMedianRank.frozen)} → #${phoneMedianRank.final}`,
    caption: `median rank of the real song for a 10-second phone clip, out of ${n(catalog.withAudio)} (frozen MERT → ours)`,
    tone: 'iris',
  },
  {
    trap: 'The genre score flatters us',
    method: 'Logistic-regression probe, and k-means against genre (NMI 0.16 → 0.31).',
    value: `${genreAgreementBy.hipHop.toFixed(2)} vs ${genreAgreementBy.christian.toFixed(2)}`,
    caption:
      'genre agreement, hip-hop vs Christian music: a genre that is a sound gets found, a genre that is an audience doesn’t',
    tone: 'lime',
  },
  {
    trap: 'Our tempo is wrong',
    method: 'Tempo checked against 5,892 real MIDI files, with confidence intervals.',
    value: `${pct(tempoVsMidi.spotify)} vs ${pct(tempoVsMidi.preview)}`,
    caption: 'Spotify’s whole-song tempo vs our 30-second estimate, so the re-rank uses Spotify’s',
    tone: 'fog',
  },
  {
    trap: 'Hits are just famous artists',
    method: 'Gradient boosting, cross-validation with whole artists held out.',
    value: `${sound.toFixed(2)} vs ${artist.toFixed(2)}`,
    caption: 'AUC for spotting a hit from sound vs from the artist’s popularity, 1.5M songs',
    tone: 'coral',
  },
];

export function MethodsSlide() {
  return (
    <SlideFrame
      kicker="Part 1 · Methods"
      title="Six ways we could have fooled ourselves, and the method that checked each"
      lede="Standard methods, each picked for one specific risk. The model numbers are on artists it never heard."
      layout="stack"
    >
      <div className="methods">
        {CHECKS.map((c, i) => (
          <Reveal key={c.trap} i={3 + i} className={`methods__card methods__card--${c.tone}`}>
            <p className="methods__trap mono">“{c.trap}”</p>
            <h3 className="methods__method">{c.method}</h3>
            {c.value ? <p className="methods__value">{c.value}</p> : <TrainingCurves />}
            <p className="methods__caption">{c.caption}</p>
          </Reveal>
        ))}
      </div>
    </SlideFrame>
  );
}
