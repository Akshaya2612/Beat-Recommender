import { Bars } from '../charts';
import { ChartBox, Reveal, SlideFrame, Stat } from '../SlideKit';
import { genreProbe, mert } from '../stats';

const MAP = `${import.meta.env.BASE_URL}deck/catalog-map.png`;

export function MertSlide() {
  return (
    <SlideFrame
      kicker="Turning sound into numbers"
      title="273,676 songs, 1.09 million MERT vectors: a map of music by sound"
      lede="MERT is an open music model trained on huge amounts of audio. Each preview becomes three 10-second slices and their mean, 768 numbers each, computed on rented GPUs (Modal)."
    >
      <Reveal i={3} className="panel chartpanel mappanel">
        <h3 className="panel__title">The catalog by sound alone, coloured by genre (t-SNE)</h3>
        <img
          className="mappanel__img"
          src={MAP}
          alt="t-SNE map of a sample of the catalog: hip-hop, latin, South Asian, ambient and classical, and metal form their own regions although genre was never used to place them"
        />
        <p className="panel__text">
          Genre was never used to place a song, yet hip-hop, Latin, South Asian, ambient/classical
          and metal each find their own region.
        </p>
      </Reveal>
      <div className="mert__side">
        <Reveal i={4} className="stats">
          <Stat value={`${(mert.vectors / 1e6).toFixed(2)}M`} label="vectors of 768 numbers" />
          <Stat
            value={mert.augmentedSongs.toLocaleString('en-US')}
            label="songs also embedded with simulated noise, echo and phone sound"
            tone="iris"
          />
        </Reveal>
        <Reveal i={5} className="panel chartpanel">
          <h3 className="panel__title">Genre classifier on artists never seen (accuracy)</h3>
          <ChartBox label="Horizontal bars: guessing the most common genre 0.23, Spotify's 9 features 0.25, frozen MERT 0.48, MERT plus our head 0.57">
            {(ratio) => (
              <Bars
                showValue
                formatValue={(v) => (v + 1e-9).toFixed(2)}
                data={genreProbe}
                x="features"
                series={[{ key: 'accuracy', color: 'var(--chart-3)' }]}
                ratio={ratio}
                horizontal
              />
            )}
          </ChartBox>
          <p className="panel__text">
            The audio vectors hold about twice the genre information of Spotify’s nine numbers.
          </p>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
