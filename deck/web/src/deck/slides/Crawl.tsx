import { useEffect, useState } from 'react';
import { Gauge } from '@/components/charts/gauge';
import { Icon } from '../icons';
import { CenterFrame, Reveal, Stat, useSlide } from '../SlideKit';

/** The crawler's pace on a 0-10 requests-per-second dial. */
const DIAL_MAX = 10;
const RATES = [8, 7.2, 8.6, 7.6, 8.3];

export function CrawlSlide() {
  const { active, visit } = useSlide();
  const [step, setStep] = useState(0);

  // While the slide is on screen the needle keeps working around 8 requests a second.
  useEffect(() => {
    if (!active || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const id = window.setInterval(() => {
      setStep((s) => (s + 1) % RATES.length);
    }, 1600);
    return () => {
      window.clearInterval(id);
    };
  }, [active]);

  const rate = RATES[step] ?? 8;
  return (
    <CenterFrame
      kicker="The crawl"
      title="Three batches, about five hours each, under a dollar"
      wide
    >
      <div className="crawl">
        <Reveal i={3} className="crawl__dial">
          <Gauge
            key={visit}
            value={(rate / DIAL_MAX) * 100}
            centerValue={Math.round(rate * 10) / 10}
            defaultLabel="requests / second"
            needle="line"
            ruler={{
              position: 'outside',
              ticks: 20,
              majorEvery: 5,
              labels: { min: 0, max: DIAL_MAX, format: (v: number) => String(v) },
            }}
            arcStyle="solid"
            arcThickness={0.035}
            inactiveFillOpacity={0.4}
            startAngle={148}
            endAngle={392}
            minWidth={260}
          />
          <p className="crawl__cap">
            Gentle on Deezer: about 8 requests a second, with back-off and retry.
          </p>
        </Reveal>
        <div className="crawl__side">
          <Reveal i={4} className="stats stats--col">
            <Stat value="3" label="batches, one per era" />
            <Stat value="≈ 5 h" label="per 100,000 tracks" tone="iris" />
            <Stat value="< $1" label="of Azure compute per batch" tone="lavender" />
          </Reveal>
          <Reveal i={5} className="crawl__safe">
            <span className="crawl__safe-icon">
              <Icon name="database" size={22} />
            </span>
            <p>
              <strong>Safe to crash.</strong> Progress is saved every 5 minutes, so a crash costs
              minutes, not hours.
            </p>
          </Reveal>
        </div>
      </div>
    </CenterFrame>
  );
}
