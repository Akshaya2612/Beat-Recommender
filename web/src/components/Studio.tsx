import { AnimatePresence, m } from 'motion/react';
import { useRef, type RefObject } from 'react';
import { MAX_CLIP_SECONDS, MIN_CLIP_SECONDS } from '../config';
import { formatClock } from '../lib/format';
import type { Clip } from '../types';
import { CloseIcon, UploadIcon } from './icons';
import { RecordButton } from './RecordButton';
import { StatusLine } from './StatusLine';
import { StyleSlider } from './StyleSlider';
import { Visualizer, type VisualizerMode } from './Visualizer';
import './Studio.css';

interface StudioProps {
  recording: boolean;
  seconds: number;
  levelsRef: RefObject<Uint8Array | null>;
  micError: string | null;
  clip: Clip | null;
  searching: boolean;
  groove: number;
  onGrooveChange: (value: number) => void;
  onToggleRecording: () => void;
  onFile: (file: File) => void;
  onClearClip: () => void;
  onSearch: () => void;
}

function describeStatus(props: Pick<StudioProps, 'recording' | 'seconds' | 'clip' | 'micError'>): {
  headline: string;
  detail?: string;
} {
  const { recording, seconds, clip, micError } = props;
  if (recording) {
    return {
      headline: `Listening… ${formatClock(seconds)}`,
      detail: `Keep the music close. 10 to 15 seconds is plenty (stops at ${String(MAX_CLIP_SECONDS)}).`,
    };
  }
  if (clip) {
    return { headline: 'Clip ready', detail: 'Adjust the mix if you like, then search.' };
  }
  if (micError) return { headline: 'Could not record', detail: micError };
  return {
    headline: 'Play a song near your mic',
    detail: `At least ${String(MIN_CLIP_SECONDS)} seconds. Or upload an audio file.`,
  };
}

export function Studio(props: StudioProps) {
  const { recording, levelsRef, clip, searching, groove } = props;
  const fileInput = useRef<HTMLInputElement>(null);
  const mode: VisualizerMode = searching ? 'thinking' : recording ? 'listening' : 'idle';
  const status = describeStatus(props);

  return (
    <section className="studio" aria-label="Record or upload a clip">
      <div className="studio__stage">
        <Visualizer mode={mode} levelsRef={levelsRef} />
        <div className="studio__center">
          <RecordButton
            recording={recording}
            disabled={searching}
            emphasized={!clip}
            onToggle={props.onToggleRecording}
          />
        </div>
      </div>

      <StatusLine headline={status.headline} detail={status.detail} searching={searching} />

      <AnimatePresence initial={false} mode="wait">
        {clip && !searching && !recording ? (
          <m.div
            key="ready"
            className="studio__panel"
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
          >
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
            <StyleSlider value={groove} disabled={false} onChange={props.onGrooveChange} />
            <button type="button" className="btn btn--primary" onClick={props.onSearch}>
              Find similar songs
            </button>
          </m.div>
        ) : !recording && !searching ? (
          <m.div
            key="upload"
            className="studio__panel"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
          >
            <button
              type="button"
              className="btn btn--ghost"
              onClick={() => fileInput.current?.click()}
            >
              <UploadIcon width={16} height={16} />
              Upload audio
            </button>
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
    </section>
  );
}
