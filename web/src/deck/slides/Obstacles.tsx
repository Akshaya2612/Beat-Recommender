import { Reveal, SlideFrame } from '../SlideKit';

const GROUPS = [
  [
    'Data',
    [
      [
        'Catalog is the popular end of each era',
        '“Hit” means top 10% of already-popular songs; truly unpopular songs are next',
      ],
      [
        'Half of Embeat has no genre',
        'Genre is a proxy, from the artist, checked with a hand audit',
      ],
    ],
  ],
  [
    'Audio',
    [
      [
        '30-second previews vs whole-song tempo',
        'Tempo measured on the preview for both your clip and the catalog',
      ],
      ['Lyrics and MIDI subsets are biased', 'Older, louder, more popular: left out of the models'],
    ],
  ],
  [
    'Model',
    [
      [
        'The tempo shortcut',
        'Tempo-grouped batches, same-artist and noisy pairs; tempo back only as a tie-breaker',
      ],
      [
        'Weak on phone audio',
        'Trained on noise, room and phone copies: 8% → 76% of simulated phone clips found',
      ],
    ],
  ],
  [
    'Demo',
    [
      ['Song recognition favours popular songs', 'Unknown songs fall back to matching by sound'],
      [
        'Same song under another release',
        'Filtered by title and artist, so it is never recommended back',
      ],
    ],
  ],
] as const;

export function ObstaclesSlide() {
  return (
    <SlideFrame
      kicker="Obstacles"
      title="What went wrong, what we fixed, and what still limits us"
      layout="stack"
    >
      <div className="ledger">
        {GROUPS.map(([tag, items], g) => (
          <Reveal key={tag} i={2 + g} className={`ledger__row ledger__row--${tag.toLowerCase()}`}>
            <span className="ledger__tag mono">{tag}</span>
            {items.map(([problem, fix]) => (
              <div key={problem} className="ledger__item">
                <h3>{problem}</h3>
                <p>{fix}</p>
              </div>
            ))}
          </Reveal>
        ))}
      </div>
    </SlideFrame>
  );
}
