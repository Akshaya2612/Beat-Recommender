import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { Bars } from '../charts';

/** Spearman correlation of predicted vs real popularity on held-out tracks, notebook 05. */
const popularity = [
  { model: 'Artist popularity too', rho: 0.49 },
  { model: 'Audio + genres', rho: 0.24 },
  { model: 'Audio + year, explicit, key, mode', rho: 0.18 },
  { model: 'Audio features only', rho: 0.16 },
];

export function CeilingSlide() {
  return (
    <SlideFrame
      kicker="What metadata can do"
      title="Nine summary numbers hint that sound matters little, but can’t tell what sounds alike"
      lede="The metadata alone (400K-track sample). Left: a hint for Part 2, tested later with real audio. Right: why Part 1 needed the audio itself."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Predicting popularity: Spearman correlation</h3>
        <ChartBox label="Horizontal bar chart: audio alone reaches 0.16, adding the artist's popularity 0.49">
          {(ratio) => (
            <Bars
              data={popularity}
              x="model"
              series={[{ key: 'rho', color: 'var(--chart-1)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          A track's sound explains little of its popularity; the artist explains most.
        </p>
      </Reveal>
      <div className="stack">
        <Reveal i={4} className="stats stats--col">
          <Stat
            value="170×"
            label="more same-artist neighbours than random, using only audio features"
          />
          <Stat
            value="40%"
            label="of top-10 neighbours share the genre family (12% by chance)"
            tone="iris"
          />
          <Stat
            value="0.79"
            label="AUC separating same-artist pairs from random pairs"
            tone="lavender"
          />
        </Reveal>
        <Reveal i={5} className="panel panel--note">
          <p className="panel__text">
            Mostly they find the same artist again. Nine averages can’t hear rhythm, voice or
            production, so we went and got the audio.
          </p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
