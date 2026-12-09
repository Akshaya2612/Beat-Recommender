import { ChartBox, Reveal, SlideFrame } from '../SlideKit';
import { Bars } from '../charts';
import { byGenre, byPopularity, byTempo } from '../stats';

export function ExploreSlide() {
  return (
    <SlideFrame
      kicker="Exploratory analysis"
      title="Hits are rare, tempo clusters at 120, and half the table has no genre"
      layout="stack"
    >
      <div className="trio">
        <Reveal i={2} className="panel chartpanel">
          <h3 className="panel__title">Tempo (BPM)</h3>
          <ChartBox label="Bar chart of tempo: most tracks sit between 80 and 140 BPM, peaking at 120">
            {(ratio) => (
              <Bars
                data={byTempo}
                x="bpm"
                series={[{ key: 'share', color: 'var(--chart-1)' }]}
                ratio={ratio}
              />
            )}
          </ChartBox>
          <p className="panel__text">Peak at 120 BPM, a long tail up to 190.</p>
        </Reveal>
        <Reveal i={3} className="panel chartpanel">
          <h3 className="panel__title">Popularity (0 to 1)</h3>
          <ChartBox label="Bar chart of popularity: 40% of tracks are below 0.02, only 0.5% above 0.5">
            {(ratio) => (
              <Bars
                data={byPopularity}
                x="bucket"
                series={[{ key: 'share', color: 'var(--chart-2)' }]}
                ratio={ratio}
              />
            )}
          </ChartBox>
          <p className="panel__text">26% sit at the floor; a real hit is a rare event.</p>
        </Reveal>
        <Reveal i={4} className="panel chartpanel">
          <h3 className="panel__title">Genre family (% of all tracks; 51% untagged not shown)</h3>
          <ChartBox label="Horizontal bar chart of genre families led by other, rock and pop">
            {(ratio) => (
              <Bars
                data={byGenre}
                x="family"
                series={[{ key: 'share', color: 'var(--chart-3)' }]}
                ratio={ratio}
                horizontal
              />
            )}
          </ChartBox>
          <p className="panel__text">Tags belong to the artist, not the track.</p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
