import { useEffect, useRef } from 'react';

/** Counts from 0 to `value` once. Writes to the DOM directly, so it never re-renders React. */
export function CountUp({ value, seconds = 1.2 }: { value: number; seconds?: number }) {
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      element.textContent = String(value);
      return;
    }
    const startedAt = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - startedAt) / (seconds * 1000));
      element.textContent = String(Math.round(value * (1 - (1 - progress) ** 3)));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [value, seconds]);

  return <span ref={ref}>{value}</span>;
}
