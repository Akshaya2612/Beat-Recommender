import { Reveal, SlideFrame } from '../SlideKit';

const ROWS = [
  [
    'Split by artist (train / validation / test)',
    'The real case is an artist the model has never heard; it also stops memorising artists',
    '191,585 / 27,797 / 54,294 songs; every choice made on validation',
  ],
  [
    'PCA and k-means on Spotify features',
    'Do the metadata numbers form natural groups of sound?',
    '7 components for 90% of variance; silhouette 0.17 at best: no clean groups',
  ],
  [
    'MERT, a pretrained music transformer',
    'There are no labels for “sounds alike”, so start from a model that has heard a lot of music',
    '768 numbers per 10-second slice',
  ],
  [
    'Contrastive head (InfoNCE) with augmentation',
    'Learn similarity without labels; noisy, echoey and phone copies make it survive a microphone',
    'Genre agreement 0.32 → 0.49; simulated phone clips found 8% → 76%',
  ],
  [
    'Nearest-neighbour search + tempo re-rank',
    'Top 10 of 273,676 songs in milliseconds; tempo only breaks ties so it cannot take over again',
    'Tempo agreement back to 0.83 at genre 0.48',
  ],
  [
    'Logistic regression and k-means on the vectors',
    'Do the vectors hold genre structure? (checks, not training targets)',
    'Accuracy 0.48 → 0.57; clustering vs genre (NMI) 0.16 → 0.31',
  ],
  [
    'Gradient boosting, cross-validation grouped by artist',
    'Which kind of information predicts a hit: context, sound, or the artist?',
    'All songs: sound 0.72, artist 0.91. Popular end: audio adds 0.01, artist 0.12',
  ],
  [
    'Audio vs real MIDI files, with confidence intervals',
    'Which tempo can we trust for the re-rank?',
    'Spotify’s tempo 74%, our 30-second estimate 67% (5,892 songs)',
  ],
] as const;

export function MethodsSlide() {
  return (
    <SlideFrame
      kicker="Methods"
      title="Standard methods, chosen for this question"
      lede="Each choice answers a specific risk: no labels, unknown artists, a phone in a noisy room, a model that cheats."
      layout="stack"
    >
      <Reveal i={3} className="panel methods">
        <table className="methods__table">
          <thead>
            <tr>
              <th>Method</th>
              <th>Why it fits</th>
              <th>What it showed</th>
            </tr>
          </thead>
          <tbody>
            {ROWS.map(([method, why, result]) => (
              <tr key={method}>
                <td className="methods__method">{method}</td>
                <td>{why}</td>
                <td className="mono methods__result">{result}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Reveal>
    </SlideFrame>
  );
}
