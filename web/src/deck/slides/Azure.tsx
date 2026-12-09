import { Icon, type IconName } from '../icons';
import { Reveal, SlideFrame } from '../SlideKit';

const REASONS: [IconName, string, string][] = [
  [
    'container',
    'Too much for our laptops',
    '45 million rows to read, then hundreds of thousands of audio previews to fetch, store and embed: about 147 GB by the end.',
  ],
  [
    'key',
    'No VM on a student plan',
    'So the crawler runs as an Azure Container Instances job instead.',
  ],
  [
    'stack',
    'One place for everything',
    'Every job reads and writes the same storage account, keyed by Spotify track_id.',
  ],
];

/** The Azure resources, nested the way they are: a group holds an account that holds a container. */
function Nest() {
  return (
    <div className="nest">
      <div className="nest__box">
        <span className="nest__tag mono">Resource group · msis510</span>
        <div className="nest__box nest__box--account">
          <span className="nest__tag mono">Storage account · fundamentalsofml510</span>
          <div className="nest__item">
            <span className="nest__ico">
              <Icon name="database" size={26} />
            </span>
            <strong>Blob container</strong>
            <span className="mono">deezer</span>
          </div>
        </div>
        <div className="nest__bus" aria-label="The job reads from and writes to the blob container">
          <span className="nest__arrow nest__arrow--up" aria-hidden="true" />
          <span className="nest__bus-label mono">reads and writes</span>
          <span className="nest__arrow nest__arrow--down" aria-hidden="true" />
        </div>
        <div className="nest__item nest__item--job">
          <span className="nest__ico">
            <Icon name="container" size={26} />
          </span>
          <strong>Container Instances</strong>
          <span className="mono">one resumable crawl job</span>
        </div>
      </div>
    </div>
  );
}

export function AzureSlide() {
  return (
    <SlideFrame
      kicker="Inside Azure"
      title="Too big for our laptops, so everything goes to Azure"
      lede="Now that we have room to spare, we can crawl and fetch the audio."
    >
      <Reveal i={3} className="reasons">
        {REASONS.map(([icon, title, text]) => (
          <div key={title} className="reasons__item">
            <span className="reasons__icon">
              <Icon name={icon} size={28} />
            </span>
            <div>
              <h3>{title}</h3>
              <p>{text}</p>
            </div>
          </div>
        ))}
      </Reveal>
      <Reveal i={4} className="nestpanel">
        <h3 className="nestpanel__title">What lives in Azure</h3>
        <Nest />
      </Reveal>
    </SlideFrame>
  );
}
