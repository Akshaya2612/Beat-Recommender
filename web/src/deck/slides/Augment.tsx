import { Bars } from '../charts';
import { crawlOutcome } from '../stats';
import { m } from 'motion/react';
import { ChartBox, Reveal, SlideFrame, useSlide } from '../SlideKit';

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

export function AugmentSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Our own dataset"
      title="Embeat tells us what a song is. We went and got how it sounds."
      lede="The ~100,000 most popular songs of each era (1980–99, 2000–20, 2021–25), one per recording. A resumable crawler on Azure looked each one up on Deezer by its ISRC and saved a 30-second preview."
    >
      <div
        className="funnel"
        role="img"
        aria-label="Funnel from 45 million tracks to 298,790 selected and 273,676 with audio, on a log scale"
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
      <Reveal i={4} className="panel chartpanel">
        <h3 className="panel__title">What the crawl returned (songs)</h3>
        <ChartBox label="Horizontal bars: 273,676 previews found, 17,675 with no preview, 5,250 with no ISRC match, 1,691 rate-limited, 498 failed">
          {(ratio) => (
            <Bars
              data={crawlOutcome}
              x="result"
              series={[{ key: 'songs', color: 'var(--chart-1)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Coverage stays between about 74% and 96% for every release year and popularity level, so
          the missing songs are not one kind of song. Previews are copyrighted: kept private, never
          redistributed; the crawler rebuilds the set from track IDs.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
