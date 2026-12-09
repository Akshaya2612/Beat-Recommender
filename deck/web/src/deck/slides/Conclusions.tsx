import { heardAlikeVerdict } from '../heardAlikeText';
import { Reveal, SlideFrame } from '../SlideKit';
import { heardAlike } from '../stats';

const found = heardAlikeVerdict().finding;
const { siblings: sib, era } = heardAlike;

const COLUMNS: (readonly [string, readonly string[]])[] = [
  [
    'What we found',
    [
      'Part 1: “sounds alike” is learnable from audio: genre agreement 0.32 → 0.48 on unseen artists.',
      ...(found ? [found] : []),
      ...(sib
        ? [
            `Not even by the same artist: ${Math.round(sib.hitSiblingsNotHits * 100)}% of a hit’s closest-sounding siblings aren’t hits.`,
          ]
        : []),
      ...(era
        ? [
            `Sound carries the decade: ${Math.round(era.sameDecade.sound * 100)}% of sound-alikes share it (${Math.round(era.sameDecade.genreAnyDecade * 100)}% by genre). Pop isn’t a sound; each decade is.`,
          ]
        : []),
    ],
  ],
  [
    'Limits',
    [
      'Popularity is today’s streams, not chart history, and our audio covers the popular end of each era.',
      'Genre labels belong to the artist, not the track.',
      'Association, not cause: fame and hits feed each other.',
    ],
  ],
  [
    'Next',
    [
      'Crawl a random, not just popular, sample and repeat the direct test across all songs.',
      'Blind listening test: do people hear the matches as alike?',
      'Turn it around: put the unheard sound-alikes next to the hits, the artist we found by accident.',
    ],
  ],
];

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Sounding like a hit doesn’t get you heard, not even next to your own hit."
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
          Builds on Salganik, Dodds and Watts (2006) and Interiano et al. (2018).
        </p>
      </Reveal>
    </SlideFrame>
  );
}
