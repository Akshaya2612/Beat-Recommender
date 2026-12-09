import { m } from 'motion/react';
import { Reveal, SlideFrame, useSlide } from '../SlideKit';

const STEPS = [
  [
    'Every song has a popularity score',
    'Spotify gives it a number from 0 to 1 for how much it is played right now. Most songs sit near zero, and only 0.5% pass 0.5.',
  ],
  [
    'The score is a snapshot of today (2026)',
    'A 1975 song carries the score it has today, not the one it had in 1975. We read it when we crawled, in 2026, so older songs look less popular than they were.',
  ],
  [
    'So we compare a song with its own decade',
    'A hit is a song in the top 10% of its decade. A single cutoff would mostly pick recent songs.',
  ],
] as const;

/** Share of each era's tracks labelled a hit, under each rule. */
const RULES = [
  {
    name: 'One cutoff at 0.60',
    color: 'var(--chart-3)',
    rows: [
      ['2020s', 23],
      ['1980s and 90s', 3],
    ],
  },
  {
    name: 'Top 10% of own decade',
    color: 'var(--chart-1)',
    rows: [
      ['2020s', 10],
      ['1980s and 90s', 10],
    ],
  },
] as const;

export function PopularitySlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Hits are rare, and popularity is a snapshot"
      lede="Before predicting hits, we needed a fair way to say what a hit is."
    >
      <div className="steps">
        {STEPS.map(([title, text], i) => (
          <Reveal key={title} i={3 + i} className="steps__item">
            <div className="steps__row">
              <span className="steps__n mono">{i + 1}</span>
              <div>
                <h3>{title}</h3>
                <p>{text}</p>
              </div>
            </div>
          </Reveal>
        ))}
      </div>
      <Reveal i={4} className="panel cuts">
        <h3 className="panel__title">Share of songs called a hit</h3>
        {RULES.map((rule, r) => (
          <div key={rule.name} className="cuts__rule">
            <p className="cuts__name">{rule.name}</p>
            {rule.rows.map(([era, v], i) => (
              <div key={era} className="cuts__row">
                <span>{era}</span>
                <span className="evalt__track">
                  <m.span
                    className="evalt__fill"
                    style={{ background: rule.color }}
                    initial={false}
                    animate={{ width: active ? `${v * 3}%` : '0%' }}
                    transition={{ delay: 0.6 + r * 0.4 + i * 0.15, duration: 0.9 }}
                  />
                </span>
                <span className="mono">{v}%</span>
              </div>
            ))}
          </div>
        ))}
        <p className="panel__text">
          2025 alone holds 16% of the table, and recent songs score high. With one cutoff, the label
          mostly tells you how new a song is.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
