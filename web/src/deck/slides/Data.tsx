import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { YearArea } from '../charts';
import { byYear } from '../stats';

const years = byYear.map((d) => ({ date: new Date(d.year, 0, 1), share: d.share }));

export function DataSlide() {
  return (
    <SlideFrame
      kicker="The data"
      title="Embeat: 45 million Spotify tracks, and a very uneven picture"
      lede="A public table of Spotify metadata and audio features. No audio, no lyrics: that is the gap the rest of the project fills."
    >
      <div className="stack">
        <Reveal i={3} className="stats">
          <Stat value="45.06M" label="tracks, 27 variables each" />
          <Stat value="3.24M" label="distinct artists; the top 1% hold 34% of tracks" tone="iris" />
          <Stat value="51%" label="of tracks have no genre tag at all" tone="lavender" />
          <Stat
            value="13.6%"
            label="of rows are repeats of the same song (re-releases, compilations)"
            tone="plain"
          />
        </Reveal>
        <Reveal i={4} className="panel panel--note">
          <p className="panel__text">
            Spotify stores placeholders instead of blanks (tempo 0, year 0). Cleaning removes under
            0.5% of rows, so the table is clean but not balanced: it is dominated by recent
            releases.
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
