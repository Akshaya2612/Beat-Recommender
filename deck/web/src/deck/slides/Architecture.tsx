import type { CSSProperties } from 'react';
import { Icon, type IconName } from '../icons';
import { Reveal, SlideFrame } from '../SlideKit';

interface Node {
  id: string;
  icon: IconName;
  name: string;
  where: string;
  note: string;
  /** What it exchanges with the storage hub. */
  io?: string;
  azure?: boolean;
  /** Reads from and writes to the storage hub. */
  spoke?: boolean;
}

const NODES: Node[] = [
  {
    id: 'embeat',
    icon: 'database',
    name: 'Embeat',
    where: 'Hugging Face',
    note: '45M rows of metadata',
  },
  {
    id: 'crawler',
    icon: 'container',
    name: 'Crawler',
    where: 'Azure Container Instances',
    note: '298,790 songs: ISRC → 30-s Deezer preview',
    io: '273,676 previews',
    azure: true,
    spoke: true,
  },
  {
    id: 'embed',
    icon: 'chip',
    name: 'Embedding job',
    where: 'Modal L4 GPUs',
    note: 'MERT: 3 slices + mean per song',
    io: '1.09M vectors',
    spoke: true,
  },
  {
    id: 'train',
    icon: 'network',
    name: 'Training',
    where: 'Colab T4',
    note: 'contrastive head, index, evaluation',
    io: 'model + results',
    spoke: true,
  },
  {
    id: 'demo',
    icon: 'app',
    name: 'Demo app',
    where: 'Hugging Face Space',
    note: 'ZeroGPU, song recognition (AudD)',
    io: 'model files',
    spoke: true,
  },
  {
    id: 'site',
    icon: 'globe',
    name: 'This website',
    where: 'GitHub Pages',
    note: 'record, upload, play',
  },
];

export function ArchitectureSlide() {
  return (
    <SlideFrame
      kicker="Backup · Collecting our own data"
      title={
        <>
          A pipeline we built: one <span className="azure">Azure</span> storage account at the
          centre
        </>
      }
      lede="Each stage runs where it is cheapest or free, reads and writes the same storage keyed by Spotify track_id, and resumes on its own after a crash. Per 100,000 songs: about 5 hours and under $1 to crawl, about 1 hour of GPU to embed."
      layout="stack"
    >
      <div className="arch">
        {NODES.map((n, i) => (
          <Reveal
            key={n.id}
            i={3 + i}
            className={`arch__node ${n.azure ? 'arch__node--azure' : ''}`}
          >
            <span className="arch__icon">
              <Icon name={n.icon} size={30} />
            </span>
            <span className="arch__where mono">{n.where}</span>
            <strong className="arch__name">{n.name}</strong>
            <span className="arch__note">{n.note}</span>
            {i < NODES.length - 1 ? <span className="arch__next" aria-hidden="true" /> : null}
          </Reveal>
        ))}
        {NODES.map((n, i) =>
          n.spoke ? (
            <span
              key={`${n.id}-spoke`}
              className="arch__spoke"
              style={{ gridColumn: i + 1, '--d': `${(i * 0.37).toFixed(2)}s` } as CSSProperties}
              aria-hidden="true"
            >
              <span className="arch__io mono">{n.io}</span>
            </span>
          ) : null,
        )}
        <Reveal i={9} className="arch__hub">
          <span className="arch__hubicon">
            <Icon name="stack" size={34} />
          </span>
          <span className="arch__where mono">Azure Blob Storage · container deezer</span>
          <div className="arch__files mono">
            <span>previews/</span>
            <span>merged/ manifest + MERT</span>
            <span>embeddings/ noisy copies</span>
            <span>bpm/</span>
            <span>curated/ model + results</span>
          </div>
        </Reveal>
      </div>
    </SlideFrame>
  );
}
