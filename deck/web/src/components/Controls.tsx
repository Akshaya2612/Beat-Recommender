import { AnimatePresence, m } from 'motion/react';
import { useRef } from 'react';
import { MAX_CLIP_SECONDS, MIN_CLIP_SECONDS } from '../config';
import { formatClock } from '../lib/format';
import type { SearchFailure } from '../lib/errors';
import type { Clip } from '../types';
import { ErrorNotice } from './ErrorNotice';
import { CloseIcon, UploadIcon } from './icons';
import { StatusLine } from './StatusLine';
import { StyleSlider } from './StyleSlider';
import './Controls.css';

interface ControlsProps {
  recording: boolean;
  seconds: number;
  micError: string | null;
  clip: Clip | null;
  searching: boolean;
  /** Search is switched off: nothing can be recorded or sent. */
  paused: boolean;
  failure: SearchFailure | null;
  groove: number;
  onGrooveChange: (value: number) => void;
  onFile: (file: File) => void;
  onClearClip: () => void;
  onSearch: () => void;
}

function describeStatus({
  recording,
  seconds,
  clip,
  micError,
}: Pick<ControlsProps, 'recording' | 'seconds' | 'clip' | 'micError'>): {
  headline: string;
  detail?: string;
} {
  if (recording) {
    return {
      headline: `Listening… ${formatClock(seconds)}`,
      detail: `10 to 15 seconds is plenty. Stops at ${String(MAX_CLIP_SECONDS)}.`,
    };
  }
  if (clip) return { headline: 'Clip ready', detail: 'Set the mix, then search.' };
  if (micError) return { headline: 'Could not record', detail: micError };
  return {
    headline: 'Tap the mic and play a song',
    detail: `At least ${String(MIN_CLIP_SECONDS)} seconds. Or upload an audio file.`,
  };
}

/** Status text, clip details, mix slider and the search button. */
export function Controls(props: ControlsProps) {
  const { recording, clip, searching, paused, failure, groove } = props;
  const fileInput = useRef<HTMLInputElement>(null);
  const status = paused
    ? { headline: 'Search is paused', detail: 'The demo is switched off for now. Check back soon.' }
    : describeStatus(props);

  return (
    <div className="controls">
      <StatusLine headline={status.headline} detail={status.detail} searching={searching} />
      {failure && !searching ? <ErrorNotice failure={failure} /> : null}

      <AnimatePresence initial={false} mode="wait">
        {paused ? null : clip && !searching && !recording ? (
          <m.div
            key="ready"
            className="controls__panel"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
            <div className="controls__row">
              <div className="clip-chip">
                <span className="clip-chip__name">{clip.name}</span>
                {clip.seconds === null ? null : (
                  <span className="mono clip-chip__time">{formatClock(clip.seconds)}</span>
                )}
                <button
                  type="button"
                  className="clip-chip__remove"
                  aria-label="Remove clip"
                  onClick={props.onClearClip}
                >
                  <CloseIcon width={14} height={14} />
                </button>
              </div>
              <button type="button" className="btn btn--primary" onClick={props.onSearch}>
                Find similar songs
              </button>
            </div>
            <StyleSlider value={groove} disabled={false} onChange={props.onGrooveChange} />
          </m.div>
        ) : !recording && !searching ? (
          <m.div
            key="upload"
            className="controls__panel"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <div className="controls__row">
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => fileInput.current?.click()}
              >
                <UploadIcon width={16} height={16} />
                Upload audio
              </button>
            </div>
            <input
              ref={fileInput}
              type="file"
              accept="audio/*"
              hidden
              onChange={(event) => {
                const file = event.currentTarget.files?.[0];
                event.currentTarget.value = '';
                if (file) props.onFile(file);
              }}
            />
          </m.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
