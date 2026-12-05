import { m } from 'motion/react';
import type { SaveState } from '../hooks/useSpotify';
import type { SearchResult } from '../types';
import { TrackCard, type SpotifyActions } from './TrackCard';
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
  show: { transition: { staggerChildren: 0.06, delayChildren: 0.1 } },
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
      <header className="results__header">
        <div>
          <h2 id="results-title" className="results__title">
            Songs that sound alike
          </h2>
          <p className="results__meta">
            {result.clipBpm === null ? 'Tempo not detected in your clip.' : null}
            {result.clipBpm === null ? null : (
              <>
                Your clip: <span className="mono">~{result.clipBpm} BPM</span>
                {result.tempoMatches === null
                  ? null
                  : ` · ${String(result.tempoMatches)}/${String(result.tracks.length)} match its tempo`}
              </>
            )}
          </p>
        </div>
        <button type="button" className="btn btn--ghost" onClick={onReset}>
          New search
        </button>
      </header>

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
    </section>
  );
}
