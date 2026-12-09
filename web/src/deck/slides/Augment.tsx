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
    value: '298,790',
    label: 'the ~100,000 most popular of each era (1980–99, 2000–20, 2021–25), one per recording',
    width: w(298_790),
  },
  {
    value: '273,676',
    label: 'with a 30-second Deezer preview and a MERT embedding (91.6%), from 54,868 artists',
    width: w(273_676),
  },
];

const RULES = [
  'Three eras, so the catalog is not just this decade',
  'Top ~100,000 by Spotify popularity in each era',
  'Valid 12-character ISRC (the key to Deezer); one row per recording',
  'Crawl on Azure containers, embeddings on Modal GPUs, training on Colab: a few dollars in all',
];

export function AugmentSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Augmenting the data"
      title="Embeat tells us what a song is. We went and got how it sounds."
      lede="The metadata gave us the shortlist; a resumable crawler fetched a 30-second preview for each song."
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
        <h3 className="panel__title">How the songs were chosen</h3>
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
