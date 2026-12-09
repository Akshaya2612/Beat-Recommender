import { m } from 'motion/react';
import { Reveal, SlideFrame, Stat, useSlide } from '../SlideKit';
import { heardAlike, hitSound, hitSoundArtist, hitSoundShift } from '../stats';

const ROWS = [...hitSound, { feature: 'Artist’s popularity', d: hitSoundArtist.all }];

/** Diverging bars: how far hits sit from the rest on each feature (Cohen's d). */
function EffectBars() {
  const { active, visit } = useSlide();
  const W = 460;
  const rowH = 30;
  const L = 130;
  const mid = L + (W - L) * 0.3;
  const scale = (W - L) * 0.7 - 30;
  const H = ROWS.length * rowH + 22;
  return (
    <svg
      className="hitsound__chart"
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Cohen's d of hits versus the rest: loudness 0.19, energy 0.12, danceability 0.09, tempo 0.05, acousticness -0.16, speechiness -0.19, instrumentalness -0.20, artist popularity 0.82"
    >
      <line x1={mid} x2={mid} y1="0" y2={H - 18} stroke="rgb(255 255 255 / 25%)" />
      {ROWS.map((r, i) => {
        const y = i * rowH + 4;
        const w = Math.abs(r.d) * scale;
        const artist = i === ROWS.length - 1;
        const tempo = r.feature === 'Tempo';
        const color = artist
          ? 'var(--color-coral-red)'
          : tempo
            ? 'var(--color-acid-lime)'
            : 'var(--chart-1)';
        return (
          <g key={r.feature}>
            <text x={L - 10} y={y + 15} textAnchor="end" className="hitsound__label">
              {r.feature}
            </text>
            <m.rect
              key={`${r.feature}-${visit}`}
              x={r.d >= 0 ? mid : mid - w}
              y={y}
              width={w}
              height={rowH - 10}
              rx="3"
              fill={color}
              style={{
                transformBox: 'fill-box',
                transformOrigin: r.d >= 0 ? 'left center' : 'right center',
              }}
              initial={{ scaleX: 0 }}
              animate={{ scaleX: active ? 1 : 0 }}
              transition={{ delay: 0.4 + i * 0.08, duration: 0.6 }}
            />
            <text
              x={r.d >= 0 ? mid + w + 6 : mid - w - 6}
              y={y + 15}
              textAnchor={r.d >= 0 ? 'start' : 'end'}
              className="hitsound__value"
              fill={color}
            >
              {r.d > 0 ? '+' : ''}
              {r.d.toFixed(2)}
            </text>
          </g>
        );
      })}
      <text x={mid - 6} y={H - 4} textAnchor="end" className="hitsound__axis">
        ← lower in hits
      </text>
      <text x={mid + 6} y={H - 4} className="hitsound__axis">
        higher in hits →
      </text>
    </svg>
  );
}

export function HitSoundSlide() {
  return (
    <SlideFrame
      kicker="Part 2 · Is there a hit sound?"
      title="There is a hit sound. It’s faint, it moves with the decade, and it isn’t tempo."
      lede="How far hits sit from other songs on each feature (Cohen’s d: 0.2 is small, 0.8 is large). Our catalog, a hit is the top 10% of its decade."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Hits vs the rest</h3>
        <EffectBars />
      </Reveal>
      <div className="stack">
        <Reveal i={4} className="stats stats--col">
          <Stat
            value={`d ${hitSound.find((r) => r.feature === 'Tempo')?.d.toFixed(2) ?? ''}`}
            label="for tempo: there is no hit tempo. Our model learned the same lesson: tempo was a shortcut, not the sound"
            tone="plain"
          />
          <Stat
            value={`d ${hitSoundShift.speech1980s.toFixed(2)} → ${hitSoundShift.speech2010s.toFixed(2)}`}
            label="for speechiness, 1980s → 2010s: rap-like vocals used to keep a song out of the hits; by the 2010s it made no difference"
            tone="iris"
          />
          <Stat
            value={
              heardAlike.era
                ? `${Math.round(heardAlike.era.sameDecade.sound * 100)}% vs ${Math.round(heardAlike.era.sameDecade.genreAnyDecade * 100)}%`
                : '?'
            }
            label="of a song’s sound-alikes come from its own decade, vs random songs of its genre. The sound carries the era more than the genre."
            tone="lavender"
          />
        </Reveal>
      </div>
    </SlideFrame>
  );
}
