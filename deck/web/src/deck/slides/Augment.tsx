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
  { value: '45,059,660', label: 'tracks in Embeat', width: 100 },
  {
    value: '298,790',
    label: 'the ~100k most popular of each era (1980-99, 2000-20, 2021-25)',
    width: w(298_790),
  },
  {
    value: '273,676',
    label: 'with 30 s of audio and a MERT embedding (91.6%)',
    width: w(273_676),
  },
];

const JOINS = [
  ['Audio', 'by ISRC, from Deezer', 91.6],
  ['Lyrics', 'exact title + artist, Genius', 20.2],
  ['MIDI', 'Spotify ID, or title + artist', 2.2],
  ['All three', '', 1.3],
] as const;

export function AugmentSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Augmenting the data"
      title="Embeat says what a song is. We added how it sounds."
      lede="Each batch is the most popular end of its era, not a random sample: those songs have previews and fit our budget. Part 2 checks all of Embeat too."
    >
      <Reveal i={3} className="panel funnelpanel">
        <h3 className="panel__title">Tracks at each stage</h3>
        <p className="funnel__note">
          Bar length follows a log scale, so 298,790 tracks still show next to 45 million.
        </p>
        <div
          className="funnel"
          role="img"
          aria-label="Funnel from 45 million tracks to 273 thousand with audio, on a log scale"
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
        </div>
      </Reveal>
      <Reveal i={4} className="panel joins">
        <h3 className="panel__title">What we attached, out of the 298,790</h3>
        <ul className="joins__list">
          {JOINS.map(([name, how, share], i) => (
            <li key={name}>
              <span className="joins__name">{name}</span>
              <span className="joins__track">
                <m.span
                  className="joins__fill"
                  initial={false}
                  animate={{ width: active ? `${share}%` : '0%' }}
                  transition={{ delay: 0.6 + i * 0.15, duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
                />
              </span>
              <span className="joins__pct mono">{share}%</span>
              {how ? <span className="joins__how">{how}</span> : null}
            </li>
          ))}
        </ul>
      </Reveal>
    </SlideFrame>
  );
}
