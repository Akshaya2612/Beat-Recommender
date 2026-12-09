import { Reveal, SlideFrame, Stat } from '../SlideKit';
import { heardAlike } from '../stats';

const pct = (v: number) => `${Math.round(v * 100)}%`;
const { siblings: sib, era } = heardAlike;

/** What people assume, and what the analysis measured instead. Numbers come from stats.ts. */
const ROWS: {
  assumed: string;
  value: string;
  measured: string;
  tone: 'teal' | 'iris' | 'lavender';
}[] = [
  {
    assumed: 'A song that sounds like a hit gets heard like one.',
    value: pct(heardAlike.hitsWith3BottomHalf),
    measured: `of hits have 3+ sound-alikes in the bottom half of their year. Correlation ${heardAlike.spearman.sound.toFixed(2)}.`,
    tone: 'teal',
  },
  {
    assumed: 'A famous name makes the song a hit.',
    value: sib ? pct(sib.hitSiblingsNotHits) : '?',
    measured: 'of a hit’s closest-sounding songs by the same artist are not hits.',
    tone: 'iris',
  },
  {
    assumed: 'Genre tells you what a song sounds like.',
    value: era ? `${pct(era.popSameDecade)} vs ${pct(era.popSameGenre)}` : '?',
    measured: 'of a pop song’s sound-alikes share its decade vs its genre. Sound carries the era.',
    tone: 'lavender',
  },
];

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Not the sound, and not only the name"
      lede="Part 1 built an ear that works on artists it never heard (0.32 → 0.48). Part 2 used it to measure three things people assume."
      layout="stack"
    >
      <div className="columns concl">
        {ROWS.map((r, i) => (
          <Reveal key={r.assumed} i={3 + i} className="panel column">
            <h3 className="column__title">Assumed</h3>
            <p className="concl__assumed">{r.assumed}</p>
            <h3 className="column__title">Measured</h3>
            <Stat value={r.value} label={r.measured} tone={r.tone} />
          </Reveal>
        ))}
      </div>
      <Reveal i={6}>
        <p className="panel__text mono hook__source">
          Limits: our audio is the popular end of each era, popularity is a snapshot, and this is
          correlation, not cause. Builds on Salganik, Dodds and Watts (2006) and Interiano et al.
          (2018).
        </p>
      </Reveal>
    </SlideFrame>
  );
}
