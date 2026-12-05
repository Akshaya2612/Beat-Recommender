import { m } from 'motion/react';
import { MicIcon, StopIcon } from './icons';
import './RecordButton.css';

interface RecordButtonProps {
  recording: boolean;
  disabled: boolean;
  /** Lime only while recording is the one action the user should take next. */
  emphasized: boolean;
  onToggle: () => void;
}

export function RecordButton({ recording, disabled, emphasized, onToggle }: RecordButtonProps) {
  const variant = recording ? 'recording' : emphasized ? 'primary' : 'quiet';
  return (
    <m.button
      type="button"
      className={`record-button record-button--${variant}`}
      aria-label={recording ? 'Stop recording' : 'Start recording'}
      disabled={disabled}
      onClick={onToggle}
      whileTap={{ scale: 0.94 }}
      whileHover={disabled ? undefined : { scale: 1.04 }}
      transition={{ type: 'spring', stiffness: 500, damping: 30 }}
    >
      {recording ? <StopIcon width={38} height={38} /> : <MicIcon width={44} height={44} />}
    </m.button>
  );
}
