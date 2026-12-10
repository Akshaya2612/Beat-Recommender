import { useId } from 'react';
import { TEMPO_MAX } from '../config';
import './StyleSlider.css';

interface StyleSliderProps {
  value: number;
  disabled: boolean;
  onChange: (value: number) => void;
}

export function StyleSlider({ value, disabled, onChange }: StyleSliderProps) {
  const id = useId();
  const percent = Math.round((value / TEMPO_MAX) * 100);
  return (
    <div className="style-slider">
      <div className="style-slider__labels">
        <label htmlFor={id}>Sound only</label>
        <span className="mono style-slider__value">tempo {percent}%</span>
        <label htmlFor={id}>Match tempo</label>
      </div>
      <input
        id={id}
        type="range"
        min={0}
        max={TEMPO_MAX}
        step={0.05}
        value={value}
        disabled={disabled}
        aria-describedby={`${id}-hint`}
        onChange={(event) => {
          onChange(event.currentTarget.valueAsNumber);
        }}
      />
      <p id={`${id}-hint`} className="sr-only">
        Left: the closest-sounding songs, whatever their tempo. Right: among those, favour songs at
        your clip's tempo, or half or double time.
      </p>
    </div>
  );
}
