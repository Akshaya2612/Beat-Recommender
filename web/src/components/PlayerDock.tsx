import { m } from 'motion/react';
import type { RefObject } from 'react';
import './PlayerDock.css';

interface PlayerDockProps {
  hostRef: RefObject<HTMLDivElement | null>;
  open: boolean;
  error: string | null;
}

/**
 * Always mounted so Spotify can attach its iframe the moment the first track is clicked;
 * it just slides out of view until something plays.
 */
export function PlayerDock({ hostRef, open, error }: PlayerDockProps) {
  return (
    <m.aside
      className="player-dock"
      aria-label="Spotify player"
      aria-hidden={!open}
      inert={!open}
      initial={false}
      animate={{ y: open ? 0 : '120%', opacity: open ? 1 : 0 }}
      transition={{ type: 'spring', stiffness: 380, damping: 36 }}
    >
      <div ref={hostRef} className="player-dock__host" />
      {error ? <p className="player-dock__error">{error}</p> : null}
    </m.aside>
  );
}
