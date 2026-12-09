import { Reveal, SlideFrame } from '../SlideKit';

const GROUPS = [
  [
    'Data',
    [
      [
        'Catalog is the popular end of each era',
        'We say so, and compare with 1.5M random songs from all of Embeat (notebook 09)',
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
        'Checked against 5,892 real MIDI files: Spotify’s tempo matches 74%, the preview’s 67%, so the catalog uses Spotify’s',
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
    'Analysis',
    [
      [
        'Hidden gems that were covers',
        'Our best bottom-of-the-charts matches were covers of hits. A cover sounding like the original proves nothing, so we dropped the result',
      ],
      [
        'White noise counted as a hit',
        'Sleep and white-noise tracks are popular and sound alike: flagged by genre and title, left out of the hit analysis',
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
