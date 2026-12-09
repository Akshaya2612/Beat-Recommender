import { Bars } from '../charts';
import { ChartBox, Legend, Reveal, SlideFrame, Stat } from '../SlideKit';
import { hitPopulation } from '../stats';

export function PopulationSlide() {
  return (
    <SlideFrame
      kicker="Part 2 · All of Embeat"
      title="Across 1.5M songs, that sound separates hits from the rest. Inside the top 5%, much less."
      lede="1.5 million random Embeat songs. A hit is the top 1% of popularity within its decade. Gradient boosting, cross-validation with whole artists held out."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">How well each kind of information predicts a hit (AUC)</h3>
        <ChartBox label="Horizontal grouped bars: on all songs, sound alone reaches 0.72 and the artist alone 0.91; inside the top 5% every signal drops, sound to 0.59 and the artist to 0.73">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => (v + 1e-9).toFixed(2)}
              data={hitPopulation}
              x="features"
              series={[
                { key: 'All songs', color: 'var(--chart-1)' },
                { key: 'Top 5% only', color: 'var(--chart-3)' },
              ]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <Legend
          items={[
            ['All songs (hit rate 1.1%)', 'var(--chart-1)'],
            ['Inside the top 5% (hit rate 20.7%)', 'var(--chart-3)'],
          ]}
        />
      </Reveal>
      <Reveal i={4} className="stats stats--col">
        <Stat
          value="0.91 vs 0.72"
          label="AUC of the artist's popularity alone vs the song's sound alone, all songs"
        />
        <Stat
          value="0.81 → 0.63"
          label="sound + year + genre, from all songs to inside the top 5%: among songs that already made it, sound tells hits apart much less"
          tone="iris"
        />
        <Stat
          value="Same artist"
          label="within an artist, the more popular songs are louder, more energetic and more danceable: sound is not just a hidden artist effect"
          tone="lavender"
        />
      </Reveal>
    </SlideFrame>
  );
}
