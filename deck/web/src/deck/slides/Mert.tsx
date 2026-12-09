import { CatalogMap } from '../CatalogMap';
import { Bars } from '../charts';
import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { genreProbe, mert, robustness } from '../stats';

export function MertSlide() {
  return (
    <SlideFrame
      kicker="Part 1 · Turning sound into numbers"
      title="A pretrained model maps the sound, but breaks through a phone"
      lede="MERT, an open music model, turns each preview into three 10-second slices and their mean, 768 numbers each, computed on rented GPUs (Modal)."
    >
      <Reveal i={3} className="panel chartpanel mappanel">
        <h3 className="panel__title">The catalog by sound alone, coloured by genre (t-SNE)</h3>
        <CatalogMap />
        <p className="panel__text">
          Genre was never used to place a song, yet hip-hop, Latin, South Asian, ambient/classical
          and metal each find their own region.
        </p>
      </Reveal>
      <div className="mert__side">
        <Reveal i={4} className="stats">
          <Stat value={`${(mert.vectors / 1e6).toFixed(2)}M`} label="vectors of 768 numbers" />
          <Stat
            value={`${Math.round(robustness.phone.frozen * 100)}%`}
            label="of 10-second clips through a simulated phone speaker found their own song in the top 10"
            tone="iris"
          />
        </Reveal>
        <Reveal i={5} className="panel chartpanel">
          <h3 className="panel__title">Genre classifier on artists never seen (accuracy)</h3>
          <ChartBox label="Horizontal bars: guessing the most common genre 0.23, Spotify's 9 features 0.25, frozen MERT 0.48">
            {(ratio) => (
              <Bars
                showValue
                formatValue={(v) => (v + 1e-9).toFixed(2)}
                data={genreProbe.slice(0, 3)}
                x="features"
                series={[{ key: 'accuracy', color: 'var(--chart-3)' }]}
                ratio={ratio}
                horizontal
              />
            )}
          </ChartBox>
          <p className="panel__text">
            Twice the genre information of Spotify’s nine numbers. But the demo is a phone in a
            room, so we train on top of it.
          </p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
