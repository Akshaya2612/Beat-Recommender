import { m } from 'motion/react';
import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react';

interface SlideState {
  active: boolean;
  /** 0 until the slide is first shown, then +1 on every visit. */
  visit: number;
  /** 1-based position in the deck. */
  number: number;
}

const SlideContext = createContext<SlideState>({ active: false, visit: 0, number: 0 });

/** Lets a slide send the viewer to another slide by id. */
// eslint-disable-next-line react-refresh/only-export-components -- tiny context that belongs next to its hook
export const NavContext = createContext<(id: string) => void>(() => undefined);
// eslint-disable-next-line react-refresh/only-export-components -- tiny hook that belongs next to its context
export const useNav = () => useContext(NavContext);

export const SlideProvider = SlideContext.Provider;
// eslint-disable-next-line react-refresh/only-export-components -- tiny hook that belongs next to its context
export const useSlide = () => useContext(SlideContext);

const ease = [0.22, 1, 0.36, 1] as const;

/** Fades and lifts its children in when the slide is shown; `i` staggers siblings. */
export function Reveal({
  i = 0,
  className,
  children,
}: {
  i?: number;
  className?: string;
  children: ReactNode;
}) {
  const { active } = useSlide();
  return (
    <m.div
      className={className}
      initial={false}
      animate={active ? { opacity: 1, y: 0 } : { opacity: 0, y: 18 }}
      transition={{ duration: 0.55, delay: active ? 0.12 + i * 0.09 : 0, ease }}
    >
      {children}
    </m.div>
  );
}

interface SlideFrameProps {
  kicker: string;
  title: ReactNode;
  lede?: ReactNode;
  children: ReactNode;
  /** `split` puts two columns side by side on wide screens, `stack` always stacks them. */
  layout?: 'split' | 'stack' | 'single';
}

/** The shared slide layout: a small label, a headline, an optional line, then the visual. */
export function SlideFrame({ kicker, title, lede, children, layout = 'split' }: SlideFrameProps) {
  const { number } = useSlide();
  return (
    <div className="slide__inner">
      <header className="slide__head">
        <Reveal>
          <p className="slide__kicker mono">
            {String(number).padStart(2, '0')} · {kicker}
          </p>
        </Reveal>
        <Reveal i={1}>
          <h2 className="slide__title">{title}</h2>
        </Reveal>
        {lede ? (
          <Reveal i={2}>
            <p className="slide__lede">{lede}</p>
          </Reveal>
        ) : null}
      </header>
      <div className={`slide__body slide__body--${layout}`}>{children}</div>
    </div>
  );
}

/**
 * For slides with little on them: the headline and the content sit together in the middle of
 * the screen, the way the "Try it" slide does, instead of the content floating far below the title.
 */
export function CenterFrame({
  kicker,
  title,
  lede,
  children,
  wide,
}: {
  kicker: string;
  title: ReactNode;
  lede?: ReactNode;
  children: ReactNode;
  wide?: boolean;
}) {
  const { number } = useSlide();
  return (
    <div className="slide__inner try try--center">
      <div className={`try__block center ${wide ? 'center--wide' : ''}`}>
        <div className="center__head">
          <Reveal>
            <p className="slide__kicker mono">
              {String(number).padStart(2, '0')} · {kicker}
            </p>
          </Reveal>
          <Reveal i={1}>
            <h2 className="slide__title">{title}</h2>
          </Reveal>
          {lede ? (
            <Reveal i={2}>
              <p className="slide__lede">{lede}</p>
            </Reveal>
          ) : null}
        </div>
        {children}
      </div>
    </div>
  );
}

/**
 * Gives a chart exactly the room it has: it measures its box and passes the aspect ratio down.
 * The chart is remounted on every visit so its entrance animation plays each time.
 */
export function ChartBox({
  children,
  label,
}: {
  children: (ratio: number) => ReactNode;
  label: string;
}) {
  const { visit } = useSlide();
  const ref = useRef<HTMLDivElement>(null);
  const [ratio, setRatio] = useState(0);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry?.contentRect ?? { width: 0, height: 0 };
      if (height > 0) setRatio(width / height);
    });
    observer.observe(el);
    return () => {
      observer.disconnect();
    };
  }, []);

  return (
    <div ref={ref} className="chartbox" role="img" aria-label={label}>
      {visit > 0 && ratio > 0 ? (
        <div key={visit} className="chartbox__inner">
          {children(ratio)}
        </div>
      ) : null}
    </div>
  );
}

/** A big number with a small caption. */
export function Stat({
  value,
  label,
  tone = 'teal',
}: {
  value: string;
  label: string;
  tone?: 'teal' | 'iris' | 'lavender' | 'plain';
}) {
  return (
    <div className={`stat stat--${tone}`}>
      <span className="stat__value">{value}</span>
      <span className="stat__label">{label}</span>
    </div>
  );
}

/** Color key under a chart. */
export function Legend({ items }: { items: readonly (readonly [string, string])[] }) {
  return (
    <ul className="legend">
      {items.map(([label, color]) => (
        <li key={label}>
          <i style={{ background: color }} />
          {label}
        </li>
      ))}
    </ul>
  );
}
