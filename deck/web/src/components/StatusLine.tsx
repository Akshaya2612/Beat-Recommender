import { AnimatePresence, m } from 'motion/react';
import { useEffect, useState } from 'react';
import './StatusLine.css';

const SEARCH_STEPS = [
  'Sending your clip…',
  'Listening to the groove and the style…',
  'Comparing it with the catalog…',
  'Still working. The model may be waking up…',
];
const STEP_MS = 3000;

/** Cycles through plausible stages while the request is in flight. */
function useSearchStep(active: boolean): string {
  const [index, setIndex] = useState(0);
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => {
      setIndex((current) => Math.min(current + 1, SEARCH_STEPS.length - 1));
    }, STEP_MS);
    return () => {
      window.clearInterval(timer);
      setIndex(0);
    };
  }, [active]);
  return SEARCH_STEPS[index] ?? '';
}

interface StatusLineProps {
  headline: string;
  detail?: string;
  searching: boolean;
}

export function StatusLine({ headline, detail, searching }: StatusLineProps) {
  const step = useSearchStep(searching);
  const text = searching ? step : headline;
  return (
    <div className="status-line" role="status" aria-live="polite">
      <div className="status-line__headline">
        <AnimatePresence mode="wait" initial={false}>
          <m.span
            key={text}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.2 }}
          >
            {text}
          </m.span>
        </AnimatePresence>
      </div>
      {!searching && detail ? <p className="status-line__detail">{detail}</p> : null}
    </div>
  );
}
