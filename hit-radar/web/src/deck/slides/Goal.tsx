import { m } from 'motion/react';
import { Reveal, SlideFrame, useSlide } from '../SlideKit';

/** Deterministic scatter, so the picture is the same on every visit. */
function scatter(count: number) {
  let seed = 7;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  return Array.from({ length: count }, () => ({ x: 16 + rand() * 268, y: 14 + rand() * 172 }));
}

const POINTS = scatter(64);
const QUERY = { x: 150, y: 100 };
const NEAREST = POINTS.map((p, i) => ({ ...p, i, d: Math.hypot(p.x - QUERY.x, p.y - QUERY.y) }))
  .sort((a, b) => a.d - b.d)
  .slice(0, 10);
const NEAR_IDS = new Set(NEAREST.map((p) => p.i));

function FingerprintArt() {
  const { active } = useSlide();
  return (
    <svg viewBox="0 0 300 200" className="art" aria-hidden="true">
      {POINTS.slice(0, 40).map((p, i) => (
        <circle key={i} cx={p.x} cy={p.y} r="2.5" className="art__dot" />
      ))}
      <m.circle
        cx="170"
        cy="96"
        r="7"
        className="art__hit"
        initial={false}
        animate={active ? { scale: [0, 1.4, 1] } : { scale: 0 }}
        transition={{ delay: 0.5, duration: 0.6 }}
      />
      <m.circle
        cx="170"
        cy="96"
        r="16"
        className="art__ring"
        initial={false}
        animate={active ? { scale: [0.4, 1.6], opacity: [0.8, 0] } : { opacity: 0 }}
        transition={{ delay: 0.6, duration: 1.4, repeat: Infinity }}
      />
    </svg>
  );
}

function NeighboursArt() {
  const { active } = useSlide();
  return (
    <svg viewBox="0 0 300 200" className="art" aria-hidden="true">
      {POINTS.map((p, i) => (
        <circle
          key={i}
          cx={p.x}
          cy={p.y}
          r={NEAR_IDS.has(i) ? 4 : 2.5}
          className={NEAR_IDS.has(i) ? 'art__near' : 'art__dot'}
        />
      ))}
      {NEAREST.map((p, k) => (
        <m.line
          key={p.i}
          x1={QUERY.x}
          y1={QUERY.y}
          x2={p.x}
          y2={p.y}
          className="art__link"
          initial={false}
          animate={active ? { pathLength: 1, opacity: 1 } : { pathLength: 0, opacity: 0 }}
          transition={{ delay: 0.5 + k * 0.07, duration: 0.45 }}
        />
      ))}
      <circle cx={QUERY.x} cy={QUERY.y} r="6" className="art__hit" />
    </svg>
  );
}

export function GoalSlide() {
  return (
    <SlideFrame
      kicker="The question"
      title={
        <>
          Do songs that <em>sound</em> alike
          <br />
          get <em>heard</em> alike?
        </>
      }
      lede="Step 1: teach a model to hear which songs sound alike, from the audio alone. Step 2: check whether songs that sound alike get the same attention."
    >
      <Reveal i={3} className="panel compare">
        <h3 className="panel__title">Shazam: which recording is this?</h3>
        <FingerprintArt />
        <p className="panel__text">
          One exact answer for a known recording. We use it only to recognise the song you play.
        </p>
      </Reveal>
      <Reveal i={4} className="panel compare">
        <h3 className="panel__title">Us: what else sounds like it?</h3>
        <NeighboursArt />
        <p className="panel__text">
          Ten nearest songs out of 273,676, by sound alone. Works for a song nobody has played yet.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
