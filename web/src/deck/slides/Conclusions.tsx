import { Reveal, SlideFrame } from '../SlideKit';

const COLUMNS = [
  [
    'What we found',
    [
      'Sounding alike is learnable from audio alone: genre agreement 0.22 → 0.48 on artists the model never heard, and it holds up under simulated phone sound.',
      'Sound predicts hits only modestly (AUC 0.72 across all songs) and the artist far better (0.91); among popular songs, our audio adds 0.01 and the artist 0.12.',
      'Sounding alike is not being heard alike: a hit’s 10 closest-sounding songs hold 1.3 hits, against 1.1 at random. Even on one album: Blank Space (72/100) vs its closest match (52/100).',
      'Our first model was right for the wrong reason. Trying to break our own model was the most useful test.',
    ],
  ],
  [
    'Limits',
    [
      'Popularity is today’s streams, not chart history, and the catalog covers the popular end of each era.',
      'Genre labels belong to the artist, not the track.',
      'Association, not cause: fame and hits feed each other.',
      'What splits songs by the same artist (which one is the single, the video, the marketing) is not in our data.',
    ],
  ],
  [
    'Next',
    [
      'Crawl a random, not just popular, sample to repeat the audio-embedding analysis across all songs.',
      'Blind listening test: do people hear the matches as alike?',
      'Add release data (singles, videos, playlist placements) to explain the gaps within an artist.',
    ],
  ],
] as const;

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Songs that sound alike are not heard alike. What decides it is mostly outside the audio."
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
    </SlideFrame>
  );
}
