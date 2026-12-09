import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { YearArea } from '../charts';
import { byYear } from '../stats';

const years = byYear.map((d) => ({ date: new Date(d.year, 0, 1), share: d.share }));

const VARS = ['track id', 'song title', 'bpm', 'key', 'duration', 'loudness', 'danceability'];

export function DataSlide() {
  return (
    <SlideFrame
      kicker="The data"
      title="Embeat knows how popular 45 million songs are, but not how they sound"
      lede="It describes every song with numbers, but has no audio and no lyrics. That is the gap the rest of the project fills."
    >
      <div className="stack">
        <Reveal i={3} className="stats">
          <Stat value="45.06M" label="tracks" />
          <Stat value="27" label="variables per track" tone="iris" />
          <Stat value="9.94 GB" label="on disk" tone="lavender" />
          <Stat value="3.24M" label="artists" tone="plain" />
        </Reveal>
        <Reveal i={4} className="panel panel--note">
          <p className="vars__title">Some of the 27 variables</p>
          <ul className="vars">
            {VARS.map((v) => (
              <li key={v} className="vars__chip mono">
                {v}
              </li>
            ))}
          </ul>
          <p className="panel__text">
            Hugging Face, CC BY-NC 4.0. It looks like a snapshot from late 2025 to early 2026,
            inferred from which songs and artists are in it.
          </p>
        </Reveal>
      </div>
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Tracks per release year (% of the table)</h3>
        <ChartBox label="Area chart: share of tracks per release year, rising sharply after 2015">
          {(ratio) => (
            <YearArea data={years} dataKey="share" ratio={ratio} color="var(--chart-1)" />
          )}
        </ChartBox>
      </Reveal>
    </SlideFrame>
  );
}
