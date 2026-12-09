import { Reveal, SlideFrame } from '../SlideKit';

const COLUMNS = [
  [
    'What we found',
    [
      'Sounding alike is learnable from audio alone: genre agreement 0.22 → 0.48 on artists the model never heard, and it holds up under simulated phone sound.',
      'Sound predicts hits only modestly (AUC 0.72 across all songs) and the artist far better (0.91); among popular songs, our audio adds 0.01 and the artist 0.12.',
      'Our first model was right for the wrong reason. Trying to break our own model was the most useful test.',
    ],
  ],
  [
    'Limits',
    [
      'Popularity is today’s streams, not chart history, and the catalog covers the popular end of each era.',
      'Genre labels belong to the artist, not the track.',
      'Association, not cause: fame and hits feed each other.',
    ],
  ],
  [
    'Next',
    [
      'Crawl a random, not just popular, sample to repeat the audio-embedding analysis across all songs.',
      'Blind listening test: do people hear the matches as alike?',
      'Measure the popularity gap between each hit and its closest-sounding songs.',
    ],
  ],
] as const;

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Sound gets you in the room. Who you are decides who gets heard."
      layout="stack"
    >
      <div className="columns">
        {COLUMNS.map(([title, items], i) => (
          <Reveal key={title} i={2 + i} className="panel column">
            <h3 className="column__title">{title}</h3>
            <ul className="column__list">
              {items.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </Reveal>
        ))}
      </div>
      <Reveal i={5}>
        <p className="panel__text mono hook__source">
          UW MSIS 510 coursework, non-commercial. Data: Embeat (CC BY-NC), Deezer previews (kept
          private, never redistributed), GigaMIDI, Lakh MIDI, Genius. Models: MERT, CLAP. Not
          affiliated with Spotify, Deezer or Hugging Face.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
