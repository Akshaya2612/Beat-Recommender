import { useId } from 'react';
import './StyleSlider.css';

interface StyleSliderProps {
  value: number;
  disabled: boolean;
  onChange: (value: number) => void;
}

export function StyleSlider({ value, disabled, onChange }: StyleSliderProps) {
  const id = useId();
  const percent = Math.round(value * 100);
  return (
    <div className="style-slider">
      <div className="style-slider__labels">
        <label htmlFor={id}>Style</label>
        <span className="mono style-slider__value">
          {100 - percent}% / {percent}%
        </span>
        <label htmlFor={id}>Groove</label>
      </div>
      <input
        id={id}
        type="range"
        min={0}
        max={1}
        step={0.05}
        value={value}
        disabled={disabled}
        aria-describedby={`${id}-hint`}
        onChange={(event) => {
          onChange(event.currentTarget.valueAsNumber);
        }}
      />
      <p id={`${id}-hint`} className="style-slider__hint">
        Style follows overall sound and genre. Groove follows rhythm and feel, and copes better with
        a noisy mic.
      </p>
    </div>
  );
}
