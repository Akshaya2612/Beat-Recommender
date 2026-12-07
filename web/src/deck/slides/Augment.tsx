import { m } from 'motion/react';
import { Reveal, SlideFrame, useSlide } from '../SlideKit';

interface Stage {
  value: string;
  label: string;
  /** Bar width on a log scale, as a share of the widest bar. */
  width: number;
}

const START = 4;
const SPAN = Math.log10(45_059_660) - START;
const w = (n: number) => Math.max(24, ((Math.log10(n) - START) / SPAN) * 100);

const STAGES: Stage[] = [
  { value: '45,059,660', label: 'tracks in embeat', width: 100 },
  {
    value: '150,000',
    label: 'most popular releases since 2021 with a valid ISRC',
    width: w(150_000),
  },
  {
    value: '100,000',
    label: 'one track per recording (ISRC), top by popularity',
    width: w(100_000),
  },
  {
    value: '≈ 94,000',
    label: 'with a 30-second Deezer preview: our audio catalog',
    width: w(94_000),
  },
];

const RULES = [
  'Released 2021 or later',
  'Valid 12-character ISRC (the key to Deezer)',
  'No remasters, deluxe or re-recorded titles',
  'Top by Spotify popularity, one row per ISRC',
];

export function AugmentSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Augmenting the data"
      title="Embeat tells us what a song is. We went and got how it sounds."
      lede="The metadata gave us the shortlist; a crawler fetched the audio for it."
    >
      <div
        className="funnel"
        role="img"
        aria-label="Funnel from 45 million tracks to about 94 thousand with audio, on a log scale"
      >
        {STAGES.map((s, i) => (
          <div className="funnel__row" key={s.value}>
            <m.div
              className={`funnel__bar funnel__bar--${i}`}
              initial={false}
              animate={{ width: active ? `${s.width}%` : '0%' }}
              transition={{ delay: 0.35 + i * 0.18, duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
            >
              <span className="funnel__value">{s.value}</span>
            </m.div>
            <p className="funnel__label">{s.label}</p>
          </div>
        ))}
        <p className="funnel__note mono">log scale</p>
      </div>
      <Reveal i={4} className="panel rules">
        <h3 className="panel__title">How the 100,000 were chosen</h3>
        <ol className="rules__list">
          {RULES.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ol>
        <p className="panel__text">
          Audio previews are copyrighted: we keep them in a private store and never redistribute
          them. Anyone can rebuild the set from the track IDs.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
