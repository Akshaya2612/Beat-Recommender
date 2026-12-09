import { Reveal, SlideFrame } from '../SlideKit';

/** Three findings, each led by its number. Limits and caveats live in the appendix (Obstacles). */
const FINDINGS = [
  {
    tag: 'We can hear it',
    value: '0.22 → 0.48',
    tone: 'teal',
    head: 'Sound-alikes, found from audio alone',
    text: 'Top-10 genre agreement on artists the model never heard. And genre is only a rough yardstick: the label belongs to the artist, and a genre’s sound drifts across decades.',
  },
  {
    tag: 'Sounding alike isn’t enough',
    value: '1.3 vs 1.1',
    tone: 'iris',
    head: 'hits among a hit’s 10 sound-alikes, vs 10 random songs',
    text: 'Even on one album: Blank Space 72, its closest match 52. Within an artist, the bigger hits tend to be the louder, more energetic, more danceable ones: small differences, big gaps.',
  },
  {
    tag: 'The name decides',
    value: '0.91 vs 0.72',
    tone: 'lavender',
    head: 'predicting a hit from the artist alone, vs from the sound alone (AUC)',
    text: 'Covers of hits can sound almost identical to the original and still sit near 1/100. Same sound, different name, different fate.',
  },
] as const;

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Sounding alike gets you found. Your name gets you heard."
      layout="stack"
    >
      <div className="verdict__wrap">
        <div className="verdict">
          {FINDINGS.map((f, i) => (
            <Reveal key={f.tag} i={2 + i} className={`verdict__card verdict__card--${f.tone}`}>
              <span className="verdict__tag mono">
                {String(i + 1).padStart(2, '0')} · {f.tag}
              </span>
              <span className="verdict__value">{f.value}</span>
              <h3 className="verdict__head">{f.head}</h3>
              <p className="verdict__text">{f.text}</p>
            </Reveal>
          ))}
        </div>
        <Reveal i={5}>
          <p className="verdict__next mono">
            Next: release data (singles, videos, playlists) and a blind listening test.
          </p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
