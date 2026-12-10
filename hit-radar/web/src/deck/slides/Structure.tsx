import { ChartBox, Reveal, SlideFrame } from '../SlideKit';
import { Bars } from '../charts';
import { pcaAudio } from '../stats';

/** Share of the 400k sample per k-means cluster (k = 8), from notebook 03. */
const clusters = [
  { name: 'Mainstream C', share: 23 },
  { name: 'Mainstream B', share: 16 },
  { name: 'Mellow acoustic', share: 14 },
  { name: 'Explicit hip hop', share: 12 },
  { name: 'Instrumental electronic', share: 12 },
  { name: 'Quiet acoustic', share: 11 },
  { name: 'Spoken word', share: 7 },
  { name: 'Mainstream A', share: 5 },
];

export function StructureSlide() {
  return (
    <SlideFrame
      kicker="Structure"
      title="The metadata is a continuum, not a set of neat groups"
      lede="PCA shows how many independent directions the data really has. Clustering asks whether natural groups exist at all. Both test whether metadata can define sounding alike."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">PCA on audio features: variance per component (%)</h3>
        <ChartBox label="Bar chart of explained variance: the first component holds 33%, seven components reach 90%">
          {(ratio) => (
            <Bars
              data={pcaAudio}
              x="pc"
              series={[{ key: 'variance', color: 'var(--chart-2)' }]}
              ratio={ratio}
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Seven components for 90% of the variance, so a 2-D map always loses most of the
          information. PC1 is an energy axis.
        </p>
      </Reveal>
      <Reveal i={4} className="panel chartpanel">
        <h3 className="panel__title">k-means with k = 8: share of tracks (%)</h3>
        <ChartBox label="Horizontal bar chart of eight cluster sizes">
          {(ratio) => (
            <Bars
              data={clusters}
              x="name"
              series={[{ key: 'share', color: 'var(--chart-3)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Silhouette never passes 0.17 and stability is moderate (ARI 0.58): clusters are a handy
          partition, not discovered classes.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
