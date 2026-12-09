import { m } from 'motion/react';
import { heardAlikeVerdict } from '../heardAlikeText';
import { Reveal, SlideFrame, Stat, useSlide } from '../SlideKit';
import { heardAlike, unheardTwins } from '../stats';

const pct = (v: number) => `${Math.round(v * 100)}%`;
const LINES = [
  ['sound', 'Its 10 sound-alikes (our model)', 'var(--chart-1)'],
  ['shelf', '10 random songs, same genre and decade', 'var(--chart-3)'],
  ['random', '10 random songs', 'var(--chart-4)'],
] as const;

/** A song's popularity (x) against the average popularity of its neighbours (y), in ten bins. */
function GapChart() {
  const { active, visit } = useSlide();
  const W = 420;
  const H = 300;
  const L = 44;
  const B = 36;
  const x = (v: number) => L + v * (W - L - 10);
  const y = (v: number) => 10 + (1 - v) * (H - B - 10);
  const pts = (key: 'sound' | 'shelf' | 'random') =>
    heardAlike.curve
      .map((c, i) => `${x((i + 0.5) / 10).toFixed(1)},${y(c[key]).toFixed(1)}`)
      .join(' ');
  return (
    <svg
      className="gap__chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label={
        heardAlike.pending
          ? 'Chart waiting for the heard-alike notebook'
          : 'Average popularity of a song’s neighbours against the song’s own popularity, for sound-alikes, same-shelf songs and random songs'
      }
    >
      {[0, 0.5, 1].map((t) => (
        <g key={t}>
          <line x1={x(0)} x2={x(1)} y1={y(t)} y2={y(t)} stroke="rgb(255 255 255 / 8%)" />
          <text x={L - 8} y={y(t) + 4} textAnchor="end" className="gap__tick">
            {t}
          </text>
          <text x={x(t)} y={H - B + 18} textAnchor="middle" className="gap__tick">
            {t}
          </text>
        </g>
      ))}
      <line
        x1={x(0)}
        y1={y(0)}
        x2={x(1)}
        y2={y(1)}
        stroke="rgb(255 255 255 / 30%)"
        strokeDasharray="4 4"
      />
      <text x={x(0.93) - 4} y={y(0.97)} textAnchor="end" className="gap__tick">
        heard exactly alike
      </text>
      <text x={(L + W) / 2} y={H - 2} textAnchor="middle" className="gap__axis">
        A song’s popularity (position in its year) →
      </text>
      <text
        transform={`translate(12 ${(H - B) / 2}) rotate(-90)`}
        textAnchor="middle"
        className="gap__axis"
      >
        Its neighbours’ average popularity →
      </text>
      {heardAlike.pending ? (
        <text x={(L + W) / 2} y={(H - B) / 2} textAnchor="middle" className="gap__pending">
          Waiting for notebooks/heard_alike.ipynb
        </text>
      ) : (
        LINES.map(([key, , color], i) => (
          <m.polyline
            key={`${key}-${visit}`}
            points={pts(key)}
            fill="none"
            stroke={color}
            strokeWidth="2.6"
            strokeLinejoin="round"
            initial={{ pathLength: 0 }}
            animate={{ pathLength: active ? 1 : 0 }}
            transition={{ delay: 0.5 + i * 0.35, duration: 1 }}
          />
        ))
      )}
    </svg>
  );
}

export function SoundAlikeSlide() {
  const verdict = heardAlikeVerdict();
  const h = heardAlike;
  const dash = '?';
  return (
    <SlideFrame
      kicker="Part 2 · The direct test"
      title={verdict.title}
      lede={`For ${h.pending ? 'each song' : `each of ${h.songs.toLocaleString('en-US')} songs`}, its 10 closest-sounding songs by other artists (Part 1’s model), against 10 random songs of the same genre and decade. Popularity is a song’s position among the same year’s songs. Never the same artist, covers or remixes.`}
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">
          If sound decided attention, the teal line would follow the diagonal
        </h3>
        <GapChart />
        <ul className="legend">
          {LINES.map(([key, label, color]) => (
            <li key={key}>
              <i style={{ background: color }} />
              {label}
            </li>
          ))}
        </ul>
      </Reveal>
      <div className="stack">
        <Reveal i={4} className="stats stats--col">
          <Stat
            value={
              h.pending ? dash : `${h.spearman.sound.toFixed(2)} vs ${h.spearman.shelf.toFixed(2)}`
            }
            label="how closely a song’s popularity tracks its sound-alikes’, vs songs of its genre and decade (1 = exactly, 0 = not at all)"
          />
          <Stat
            value={h.pending ? dash : pct(h.hitsWith3BottomHalf)}
            label="of hits have 3 or more of their 10 sound-alikes in the bottom half of their year"
            tone="iris"
          />
        </Reveal>
        <Reveal i={5} className="panel twins">
          <h3 className="panel__title">Hits and an unheard twin</h3>
          <ul className="twins__list">
            {unheardTwins.map((t) => (
              <li key={t.hit}>
                <span className="twins__hit">{t.hit}</span>
                <span className="twins__twin">
                  sounds like {t.twin} <b>· bottom {Math.round(t.pop * 100)}% of its year</b>
                </span>
              </li>
            ))}
          </ul>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
