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
          <Stat value="< $1" label="of Azure compute per 100,000 tracks" tone="iris" />
          <Stat value="91.6%" label="of the 298,790 selected songs had a preview" tone="lavender" />
          <Stat value="1 key" label="Spotify track_id names every file downstream" tone="plain" />
        </Reveal>
        <Reveal i={4} className="coverage">
          <div
            className="coverage__bar"
            role="img"
            aria-label="91.6 percent of selected songs have a preview, 8.4 percent do not"
          >
            <m.div
              className="coverage__fill"
              initial={false}
              animate={{ width: active ? '91.6%' : '0%' }}
              transition={{ delay: 0.6, duration: 1, ease: [0.22, 1, 0.36, 1] }}
            />
          </div>
          <p className="coverage__label mono">
            91.6% preview found · 8.4% no preview, no match or failed
          </p>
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
