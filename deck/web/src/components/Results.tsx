import { m, stagger } from 'motion/react';
import { useRef } from 'react';
import type { SaveState } from '../hooks/useSpotify';
import type { SearchResult } from '../types';
import { CountUp } from './CountUp';
import { TrackCard, type SpotifyActions } from './TrackCard';
import { Visualizer } from './Visualizer';
import './Results.css';

interface ResultsProps {
  result: SearchResult;
  currentTrackId: string | null;
  playing: boolean;
  onPlay: (trackId: string) => void;
  spotify: { enabled: boolean; signedIn: boolean; saves: Readonly<Record<string, SaveState>> };
  onSave: (trackId: string) => void;
  onConnect: () => void;
  onReset: () => void;
}

const list = {
  hidden: {},
  show: { transition: { delayChildren: stagger(0.06, { startDelay: 0.15 }) } },
};

export function Results({
  result,
  currentTrackId,
  playing,
  onPlay,
  spotify,
  onSave,
  onConnect,
  onReset,
}: ResultsProps) {
  const noLevels = useRef<Uint8Array | null>(null); // results never listen; the ring just glows
  const actionsFor = (id: string): SpotifyActions => ({
    enabled: spotify.enabled,
    signedIn: spotify.signedIn,
    saveState: spotify.saves[id],
    onSave: () => {
      onSave(id);
    },
    onConnect,
  });

  return (
    <section className="results" aria-labelledby="results-title">
      <aside className="results__side">
        <m.div
          className="results__orb"
          initial={{ opacity: 0, scale: 0.85 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
        >
          <Visualizer mode={playing ? 'listening' : 'idle'} levelsRef={noLevels} />
          <div className="results__stat">
            {result.clipBpm === null ? (
              <span className="results__bpm mono">&mdash;</span>
            ) : (
              <span className="results__bpm mono">
                <CountUp value={result.clipBpm} />
              </span>
            )}
            <span className="results__unit">BPM</span>
          </div>
        </m.div>

        <div className="results__text">
          <h2 id="results-title" className="results__title">
            Songs that sound alike
          </h2>
          <p className="results__meta">
            {result.clipBpm === null
              ? 'Tempo not detected in your clip.'
              : result.tempoMatches === null
                ? 'Tempo of your clip.'
                : `${String(result.tempoMatches)} of ${String(result.tracks.length)} share your clip's tempo, or half or double it.`}
          </p>
          <button type="button" className="btn btn--ghost" onClick={onReset}>
            New search
          </button>
        </div>
      </aside>

      <div className="results__main">
        <m.ol className="results__list" variants={list} initial="hidden" animate="show">
          {result.tracks.map((track) => (
            <TrackCard
              key={track.id}
              track={track}
              current={currentTrackId === track.id}
              playing={playing && currentTrackId === track.id}
              onPlay={() => {
                onPlay(track.id);
              }}
              spotify={actionsFor(track.id)}
            />
          ))}
        </m.ol>
        {result.footnote ? <p className="results__footnote">{result.footnote}</p> : null}
      </div>
    </section>
  );
}
