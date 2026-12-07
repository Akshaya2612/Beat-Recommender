import { ChartBox, Legend, Reveal, SlideFrame, Stat } from '../SlideKit';
import { Bars } from '../charts';
import { subsetBias } from '../stats';

export function EnrichSlide() {
  return (
    <SlideFrame
      kicker="More sources"
      title="Lyrics and MIDI add depth, but they are not a random sample"
      lede="Linked by exact title and artist (Genius, Lakh) or by Spotify ID (GigaMIDI)."
    >
      <div className="stack">
        <Reveal i={3} className="stats">
          <Stat value="2.42M" label="tracks with lyrics (5.37%)" />
          <Stat value="126K" label="tracks with MIDI, from GigaMIDI and MSD/LMD" tone="iris" />
          <Stat value="75K" label="with both lyrics and MIDI" tone="lavender" />
        </Reveal>
        <Reveal i={4} className="panel panel--note">
          <p className="panel__text">
            Link quality was checked by hand: about 95% of MSD links looked right in a 200-link
            sample, while GigaMIDI links without a title match are often covers or karaoke versions.
          </p>
        </Reveal>
      </div>
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Mean feature value by subset</h3>
        <ChartBox label="Grouped bars: lyrics and MIDI subsets are louder, less acoustic and less spoken than the whole table">
          {(ratio) => (
            <Bars
              data={subsetBias}
              x="feature"
              series={[
                { key: 'All tracks', color: 'var(--chart-4)' },
                { key: 'Lyrics subset', color: 'var(--chart-1)' },
                { key: 'MIDI subset', color: 'var(--chart-3)' },
              ]}
              ratio={ratio}
            />
          )}
        </ChartBox>
        <Legend
          items={[
            ['All tracks', 'var(--chart-4)'],
            ['Lyrics subset', 'var(--chart-1)'],
            ['MIDI subset', 'var(--chart-3)'],
          ]}
        />
        <p className="panel__text">
          Older (2010 vs 2017), louder, more popular. A model trained only on them would see a
          different world.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
