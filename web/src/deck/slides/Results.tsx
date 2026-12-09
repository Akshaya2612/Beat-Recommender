import { m } from 'motion/react';
import { ChartBox, Legend, Reveal, SlideFrame, useSlide } from '../SlideKit';
import { Bars } from '../charts';
import { retrieval } from '../stats';

/** First four rows of the stage 4 evaluation (see stats.ts): the shortcut. */
const runOne = retrieval.slice(0, 4);

const MIX = [
  ['Clean slice of the same song', 30, 'var(--chart-4)'],
  ['Same artist, other song', 30, 'var(--chart-2)'],
  ['Same song, noisy / echoey / phone copy', 40, 'var(--chart-1)'],
] as const;

export function ResultsSlide() {
  const { active } = useSlide();
  return (
    <SlideFrame
      kicker="Results"
      title="Our first model learned a shortcut. Tempo was too easy to cheat with."
      lede="Two slices of one song always share a tempo, so the head became a tempo detector."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Top-10 agreement on unseen artists</h3>
        <ChartBox label="Grouped bars: head v1 raises tempo agreement to 0.83 but genre agreement only to 0.37">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => v.toFixed(2)}
              data={runOne}
              x="method"
              series={[
                { key: 'Same genre', color: 'var(--chart-1)' },
                { key: 'Same tempo', color: 'var(--chart-3)' },
              ]}
              ratio={ratio}
            />
          )}
        </ChartBox>
        <Legend
          items={[
            ['Same genre', 'var(--chart-1)'],
            ['Same tempo', 'var(--chart-3)'],
          ]}
        />
        <p className="panel__text">
          Genre agreement barely moved (0.32 to 0.37) while tempo jumped to 0.83, and clustering by
          genre got worse. Through a phone mic in a noisy room, only 4% of songs found themselves.
        </p>
      </Reveal>
      <Reveal i={4} className="panel fix">
        <h3 className="panel__title">Head v2: harder training pairs</h3>
        <p className="panel__text">
          Batches are grouped by tempo so tempo cannot separate songs. Model and blend are chosen on
          validation; test numbers are reported once.
        </p>
        <div className="fix__visual">
          <div
            className="mix"
            role="img"
            aria-label="Training pairs: 40 percent degraded copies, 30 percent same artist, 30 percent clean slices"
          >
            {MIX.map(([label, share, color], i) => (
              <m.div
                key={label}
                className="mix__seg"
                style={{ background: color }}
                initial={false}
                animate={{ flexGrow: active ? share : 0 }}
                transition={{ delay: 0.5 + i * 0.15, duration: 0.8 }}
              >
                <span>{share}%</span>
              </m.div>
            ))}
          </div>
          <ul className="mix__legend">
            {MIX.map(([label, , color]) => (
              <li key={label}>
                <i style={{ background: color }} />
                {label}
              </li>
            ))}
          </ul>
        </div>
      </Reveal>
    </SlideFrame>
  );
}
