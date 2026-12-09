import { Reveal, SlideFrame } from '../SlideKit';

const COLUMNS = [
  [
    'What we found',
    [
      'Sounding alike is learnable from audio alone: genre agreement 0.22 → 0.48 on artists the model never heard, and it survives a phone mic.',
      'Sounding alike barely predicts being heard: the audio adds about 0.01 AUC, the artist’s popularity adds 0.12.',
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
      'Add truly unpopular songs and repeat the hit analysis.',
      'Blind listening test: do people hear the matches as alike?',
      'Measure the popularity gap between each hit and its closest-sounding songs.',
    ],
  ],
] as const;

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Songs that sound alike are not heard alike"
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
