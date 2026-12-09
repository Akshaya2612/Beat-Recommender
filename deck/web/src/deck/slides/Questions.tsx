import type { CSSProperties } from 'react';
import { Icon, type IconName } from '../icons';
import { CenterFrame, Reveal, Stat } from '../SlideKit';

const QUESTIONS: [IconName, string][] = [
  ['waves', 'What makes a song sound like another?'],
  ['trend', 'What makes a song popular?'],
];

const BARS = [10, 22, 14, 30, 18, 34, 12, 26, 16, 28, 11, 20];

/** Bars that keep moving, like a song playing. */
function SoundArt() {
  return (
    <svg className="qart" viewBox="0 0 120 44" aria-hidden="true">
      {BARS.map((h, i) => (
        <rect
          key={i}
          className="glyph__bar"
          x={4 + i * 9.6}
          y={22 - h / 2}
          width="5"
          height={h}
          rx="2.5"
          style={{ '--k': i } as CSSProperties}
        />
      ))}
    </svg>
  );
}

/** A rising line that draws itself again and again, with a dot riding its tip. */
function TrendArt() {
  return (
    <svg className="qart" viewBox="0 0 120 44" aria-hidden="true">
      <path className="qart__axis" d="M4 40h112M4 40V4" />
      <path className="qart__line" d="M6 36 28 28 48 31 68 16 86 20 112 6" pathLength={100} />
      <circle className="qart__dot" cx="112" cy="6" r="3.5" />
    </svg>
  );
}

export function QuestionsSlide() {
  return (
    <CenterFrame
      kicker="The goal"
      title="We asked two questions"
      lede="Part 1 answers the first, Part 2 the second. The ending joins them: do songs that sound alike get heard alike?"
      wide
    >
      <div className="questions__cols">
        <div className="questions">
          {QUESTIONS.map(([icon, q], i) => (
            <Reveal key={q} i={3 + i} className="questions__item">
              <span className="questions__icon">
                <Icon name={icon} size={34} />
              </span>
              <h3>{q}</h3>
              {i === 0 ? <SoundArt /> : <TrendArt />}
            </Reveal>
          ))}
        </div>
        <div className="stack">
          <Reveal i={5} className="stats stats--col">
            <Stat
              value="≈106K"
              label="new tracks uploaded to streaming services every day in 2025"
            />
            <Stat
              value="93M of 202M"
              label="tracks were played 10 times or less in 2024"
              tone="iris"
            />
            <Stat
              value="≈87%"
              label="of tracks stayed under 1,000 plays in 2024, the line below which Spotify pays no royalties"
              tone="lavender"
            />
          </Reveal>
          <Reveal i={6}>
            <p className="hook__source mono">
              Sources: Luminate year-end music reports 2024 and 2025, via Music Business Worldwide.
            </p>
          </Reveal>
        </div>
      </div>
    </CenterFrame>
  );
}
