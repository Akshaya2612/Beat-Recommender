import { Bars } from '../charts';
import { ChartBox, Reveal, SlideFrame } from '../SlideKit';
import { hitAuc, hitRateByArtist } from '../stats';

export function HeardSlide() {
  return (
    <SlideFrame
      kicker="Part 2 · Our audio catalog"
      title="At the top, a better ear adds nothing: our audio adds 0.01, the artist 0.12"
      lede="Our 273,676 songs are the popular end of each era. A hit is the top 10% of its decade. Gradient boosting, 5-fold cross-validation with whole artists held out."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">How well each kind of information predicts a hit (AUC)</h3>
        <ChartBox label="Horizontal bars: audio adds about 0.01 AUC (0.65 to 0.66); adding the artist's popularity reaches 0.77">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => (v + 1e-9).toFixed(2)}
              data={hitAuc}
              x="model"
              series={[{ key: 'auc', color: 'var(--chart-1)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          0.50 is a coin flip. The audio embedding adds about 0.01; the artist’s popularity adds
          0.12. The ear isn’t the limit: the same vectors find genre twice as well as Spotify’s
          numbers. Hits just sit in a narrow band of sound.
        </p>
      </Reveal>
      <Reveal i={4} className="panel chartpanel">
        <h3 className="panel__title">
          Share of songs that are hits, by the artist’s popularity (%)
        </h3>
        <ChartBox label="Bars: 2.1% of songs by the least known fifth of artists are hits, 22.8% for the best known fifth">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => `${v.toFixed(1)}%`}
              data={hitRateByArtist}
              x="fifth"
              series={[{ key: 'rate', color: 'var(--chart-3)' }]}
              ratio={ratio}
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Songs by the best-known artists are eleven times as likely to be hits. This is an
          association, not a cause: fame and hits feed each other.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
