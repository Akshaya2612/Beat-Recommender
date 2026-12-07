import { Reveal, SlideFrame } from '../SlideKit';

const GROUPS = [
  [
    'Data',
    [
      ['Half the table has no genre', 'Genre is a proxy only, checked with a hand audit'],
      ['13.6% of rows are repeats', 'One row per ISRC; the query’s own artist is excluded'],
    ],
  ],
  [
    'Audio',
    [
      ['Lyrics and MIDI subsets are biased', 'Compared to the whole table before any reuse'],
      ['Previews are copyrighted', 'Private storage; code rebuilds the set from IDs'],
    ],
  ],
  [
    'Model',
    [
      ['The tempo shortcut', 'Tempo-grouped batches, same-artist and noisy pairs'],
      ['Weak on microphone audio', 'Trained on noise, room and phone copies'],
    ],
  ],
  [
    'Infra',
    [
      ['No VM quota on a student plan', 'Container job on Azure, resumable'],
      ['Shared GPU quota on the demo', 'Daily-limit message, and a switch to pause search'],
    ],
  ],
] as const;

export function ObstaclesSlide() {
  return (
    <SlideFrame kicker="Obstacles" title="What went wrong, and what we did about it" layout="stack">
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
