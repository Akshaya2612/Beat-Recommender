import type { RefObject } from 'react';
import { RecordButton } from './RecordButton';
import { Visualizer, type VisualizerMode } from './Visualizer';
import './Stage.css';

interface StageProps {
  mode: VisualizerMode;
  levelsRef: RefObject<Uint8Array | null>;
  recording: boolean;
  searching: boolean;
  paused: boolean;
  hasClip: boolean;
  intro: boolean;
  onToggleRecording: () => void;
}

/** The ring with the record button at its center. */
export function Stage({
  mode,
  levelsRef,
  recording,
  searching,
  paused,
  hasClip,
  intro,
  onToggleRecording,
}: StageProps) {
  return (
    <div className="stage">
      <Visualizer mode={mode} levelsRef={levelsRef} intro={intro} />
      <div className="stage__center">
        <RecordButton
          recording={recording}
          disabled={searching || paused}
          emphasized={!hasClip}
          onToggle={onToggleRecording}
        />
      </div>
    </div>
  );
}
