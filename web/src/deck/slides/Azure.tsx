import { Icon, type IconName } from '../icons';
import { ChartBox, Reveal, SlideFrame } from '../SlideKit';
import { Bars } from '../charts';

/** Rough wall-clock time per stage for 100k tracks, from the Beat-Recommender README. */
const hours = [
  { stage: 'Crawl (ACI)', hours: 5 },
  { stage: 'MERT (Modal)', hours: 1 },
  { stage: 'Training (Colab)', hours: 0.4 },
  { stage: 'Robustness test', hours: 0.2 },
];

const TREE: [IconName, string, string][] = [
  ['folder', 'Resource group', 'msis510'],
  ['stack', 'Storage account', 'fundamentalsofml510'],
  ['database', 'Blob container', 'deezer: previews, manifest, embeddings, models'],
  ['share', 'File share', 'work: tracks, crawl checkpoint, logs'],
  ['container', 'Container Instances', 'one resumable crawl job'],
];

export function AzureSlide() {
  return (
    <SlideFrame
      kicker="Inside Azure"
      title="Cheap, resumable and private by design"
      lede="The whole data side costs a few dollars and one coffee break per stage."
    >
      <Reveal i={3} className="panel tree">
        <h3 className="panel__title">What lives in Azure</h3>
        <ul className="tree__list">
          {TREE.map(([icon, kind, name]) => (
            <li key={kind}>
              <span className="tree__icon">
                <Icon name={icon} size={22} />
              </span>
              <span className="mono tree__kind">{kind}</span>
              <span>{name}</span>
            </li>
          ))}
        </ul>
        <ul className="tree__facts">
          <li>Container job instead of a VM: student subscriptions have no VM quota</li>
          <li>Progress saved every 5 minutes, so a crash costs minutes, not hours</li>
          <li>Storage is private; previews are never redistributed</li>
        </ul>
      </Reveal>
      <Reveal i={4} className="panel chartpanel">
        <h3 className="panel__title">Hours of compute per stage (about)</h3>
        <ChartBox label="Horizontal bars: crawl 5 hours, embeddings 1 hour, training 25 minutes">
          {(ratio) => (
            <Bars
              data={hours}
              x="stage"
              series={[{ key: 'hours', color: 'var(--chart-1)' }]}
              ratio={ratio}
              horizontal
            />
          )}
        </ChartBox>
        <p className="panel__text">
          Crawl under $1 · embeddings a few dollars of GPU · training free · storage about $1 a
          month.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
