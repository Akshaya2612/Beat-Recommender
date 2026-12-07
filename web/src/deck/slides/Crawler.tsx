import { m } from 'motion/react';
import { Reveal, SlideFrame, Stat, useSlide } from '../SlideKit';

const STEPS = ['embeat row', 'ISRC', 'Deezer API', '30 s preview', 'Azure Blob'];

const OBSTACLES = [
  ['Student subscription: zero VM quota', 'Ran it as an Azure Container Instances job'],
  ['Deezer rate limits', 'Backs off and retries; about 7.5 previews per second'],
  ['Crashes and restarts', 'Checkpoint every 5 minutes; resumes where it stopped'],
  ['Songs with no preview', 'Marked in the manifest, kept out of the catalog'],
];

export function CrawlerSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="The crawler"
      title="From a Spotify ID to an audio file: ISRC as the bridge"
      layout="stack"
    >
      <div className="crawler">
        <Reveal i={2} className="flow">
          {STEPS.map((s, i) => (
            <div className="flow__item" key={s}>
              <span className={`flow__node ${i === STEPS.length - 1 ? 'flow__node--azure' : ''}`}>
                {s}
              </span>
              {i < STEPS.length - 1 ? <span className="flow__arrow" /> : null}
            </div>
          ))}
        </Reveal>
        <Reveal i={3} className="stats">
          <Stat value="≈ 5 h" label="to crawl 100,000 tracks" />
          <Stat value="< $1" label="of Azure compute for the whole crawl" tone="iris" />
          <Stat value="94%" label="of tracks had a preview" tone="lavender" />
          <Stat value="1 key" label="Spotify track_id names every file downstream" tone="plain" />
        </Reveal>
        <Reveal i={4} className="coverage">
          <div
            className="coverage__bar"
            role="img"
            aria-label="94 percent of tracks have a preview, 6 percent do not"
          >
            <m.div
              className="coverage__fill"
              initial={false}
              animate={{ width: active ? '94%' : '0%' }}
              transition={{ delay: 0.6, duration: 1, ease: [0.22, 1, 0.36, 1] }}
            />
          </div>
          <p className="coverage__label mono">94% preview found · 6% no match or no preview</p>
        </Reveal>
        <div className="obstacles">
          {OBSTACLES.map(([problem, fix], i) => (
            <Reveal key={problem} i={5 + i} className="panel obstacle">
              <h3 className="panel__title">{problem}</h3>
              <p className="panel__text">{fix}</p>
            </Reveal>
          ))}
        </div>
      </div>
    </SlideFrame>
  );
}
