import { m, type Variants } from 'motion/react';
import { spotifyTrackUrl } from '../lib/format';
import type { SaveState } from '../hooks/useSpotify';
import type { Track } from '../types';
import { CheckIcon, ExternalIcon, PauseIcon, PlayIcon, PlusIcon } from './icons';
import './TrackCard.css';

export interface SpotifyActions {
  enabled: boolean;
  signedIn: boolean;
  saveState: SaveState | undefined;
  onSave: () => void;
  onConnect: () => void;
}

interface TrackCardProps {
  track: Track;
  current: boolean;
  playing: boolean;
  onPlay: () => void;
  spotify: SpotifyActions;
}

const cardVariants: Variants = {
  hidden: { opacity: 0, y: 14 },
  show: { opacity: 1, y: 0, transition: { duration: 0.35, ease: [0.22, 1, 0.36, 1] } },
};

function AddToSpotify({ spotify }: { spotify: SpotifyActions }) {
  if (!spotify.signedIn) {
    return (
      <button type="button" className="btn btn--ghost" onClick={spotify.onConnect}>
        <PlusIcon width={14} height={14} />
        Add to Spotify
      </button>
    );
  }
  if (spotify.saveState === 'saved') {
    return (
      <button type="button" className="btn btn--ghost" disabled>
        <CheckIcon width={14} height={14} />
        Saved
      </button>
    );
  }
  return (
    <button
      type="button"
      className="btn btn--ghost"
      disabled={spotify.saveState === 'saving'}
      onClick={spotify.onSave}
    >
      <PlusIcon width={14} height={14} />
      {spotify.saveState === 'saving'
        ? 'Saving…'
        : spotify.saveState === 'error'
          ? 'Retry'
          : 'Add to Spotify'}
    </button>
  );
}

export function TrackCard({ track, current, playing, onPlay, spotify }: TrackCardProps) {
  const similarity = Math.min(1, Math.max(0, track.similarity));
  const details = [track.genre, track.year === null ? null : String(track.year)].filter(Boolean);
  const label = `${playing ? 'Pause' : 'Play'} ${track.name} by ${track.artist}`;

  return (
    <m.li variants={cardVariants} className={`track-card${current ? ' track-card--current' : ''}`}>
      <span className="mono track-card__rank">{String(track.rank).padStart(2, '0')}</span>

      <button
        type="button"
        className={`track-card__play${playing ? ' track-card__play--on' : ''}`}
        aria-label={label}
        aria-pressed={playing}
        onClick={onPlay}
      >
        {playing ? (
          <span className="equalizer" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        ) : (
          <PlayIcon width={16} height={16} />
        )}
        {playing ? <PauseIcon className="track-card__pause" width={16} height={16} /> : null}
      </button>

      <div className="track-card__info">
        <h3 className="track-card__title">{track.name}</h3>
        <p className="track-card__artist">{track.artist}</p>
        <div className="track-card__badges">
          {details.length > 0 ? <span className="badge">{details.join(' · ')}</span> : null}
          {track.bpm === null ? null : <span className="badge mono">{track.bpm} BPM</span>}
          {track.tempoRelation ? (
            <span className="badge badge--green">{track.tempoRelation}</span>
          ) : null}
        </div>
      </div>

      <div className="track-card__side">
        <div className="track-card__match" title="Similarity reported by the model">
          <span className="mono track-card__score">{similarity.toFixed(2)}</span>
          <div className="track-card__bar" aria-hidden="true">
            <m.div
              className="track-card__bar-fill"
              initial={{ scaleX: 0 }}
              animate={{ scaleX: similarity }}
              transition={{
                duration: 0.7,
                delay: 0.15 + track.rank * 0.04,
                ease: [0.22, 1, 0.36, 1],
              }}
            />
          </div>
        </div>
        <div className="track-card__actions">
          {spotify.enabled ? <AddToSpotify spotify={spotify} /> : null}
          <a
            className="btn btn--ghost"
            href={spotifyTrackUrl(track.id)}
            target="_blank"
            rel="noreferrer"
            aria-label={`Open ${track.name} on Spotify`}
          >
            <ExternalIcon width={14} height={14} />
            {spotify.enabled ? null : 'Open in Spotify'}
          </a>
        </div>
      </div>
    </m.li>
  );
}
