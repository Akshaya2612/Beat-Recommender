import type { CSSProperties } from 'react';
import { Icon, type IconName } from '../icons';
import { Bars } from '../charts';
import { crawlOutcome } from '../stats';
import { CenterFrame, ChartBox, Reveal } from '../SlideKit';

const BARS = [6, 14, 9, 20, 12, 22, 8, 16, 7];

const STEPS: [IconName, string, string][] = [
  ['globe', 'Deezer API', 'looked up by ISRC'],
  ['waves', '30 s preview', 'downloaded once'],
  ['stack', 'Azure Blob', 'private storage'],
];

const POINTS: [IconName, string, string][] = [
  ['lock', 'Private store', 'Previews are never redistributed or published.'],
  ['code', 'Rebuildable', 'Anyone can recreate the set from the track IDs.'],
];

const RULES = [
  'Valid 12-character ISRC',
  'No remaster, deluxe or re-recorded titles',
  'One track per ISRC',
];

export function CopyrightSlide() {
  return (
    <CenterFrame
      kicker="The audio"
      title="What if we add the audio itself? Copyright."
      lede="We cannot download and share full songs, so the ISRC, the unique recording code, is the bridge."
      wide
    >
      <div className="copyright">
        <div className="copyright__main">
          <Reveal i={3} className="cflow">
            {STEPS.map(([icon, name, sub], i) => (
              <div className="cflow__item" key={name}>
                <div
                  className={`cflow__tile ${i === STEPS.length - 1 ? 'cflow__tile--azure' : ''}`}
                >
                  {icon === 'waves' ? (
                    <svg className="cflow__wave" viewBox="0 0 64 28" aria-hidden="true">
                      {BARS.map((h, k) => (
                        <rect
                          key={k}
                          className="glyph__bar"
                          x={3 + k * 7}
                          y={14 - h / 2}
                          width="4"
                          height={h}
                          rx="2"
                          style={{ '--k': k } as CSSProperties}
                        />
                      ))}
                    </svg>
                  ) : (
                    <Icon name={icon} size={30} />
                  )}
                  <strong>{name}</strong>
                  <span>{sub}</span>
                </div>
                {i < STEPS.length - 1 ? <span className="flow__arrow" /> : null}
              </div>
            ))}
          </Reveal>
          <div className="copyright__points">
            {POINTS.map(([icon, title, text], i) => (
              <Reveal key={title} i={4 + i} className="copyright__point">
                <span className="copyright__icon">
                  <Icon name={icon} size={34} />
                </span>
                <div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </div>
              </Reveal>
            ))}
          </div>
          <Reveal i={6} className="copyright__rules">
            <span className="mono">Selection</span>
            {RULES.map((r) => (
              <span key={r} className="pill">
                {r}
              </span>
            ))}
          </Reveal>
        </div>
        <Reveal i={4} className="panel copyright__outcome">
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
            the missing songs are not one kind of song.
          </p>
        </Reveal>
      </div>
    </CenterFrame>
  );
}
