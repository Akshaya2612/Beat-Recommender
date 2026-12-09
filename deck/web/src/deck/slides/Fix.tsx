import { Bars } from '../charts';
import { ChartBox, Legend, Reveal, SlideFrame, Stat } from '../SlideKit';
import { retrieval, robustness } from '../stats';

const pct = (v: number) => `${Math.round(v * 100)}%`;

export function FixSlide() {
  return (
    <SlideFrame
      kicker="Part 1 · Results"
      title="The fix worked: genre agreement up, and tempo back as a tie-breaker"
      lede="Head v2 learns sound without the tempo shortcut. Tempo then only re-orders the 50 closest-sounding songs, so the list keeps both."
    >
      <Reveal i={3} className="panel chartpanel">
        <h3 className="panel__title">Top-10 agreement on unseen artists (273,676 songs)</h3>
        <ChartBox label="Grouped bars: the final system keeps head v2's genre agreement (0.48) and gets tempo agreement back to 0.83">
          {(ratio) => (
            <Bars
              showValue
              formatValue={(v) => (v + 1e-9).toFixed(2)}
              data={retrieval.slice(1)}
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
          Random picks: 0.09 genre, 0.23 tempo. Tempo is Spotify’s whole-song tempo, which matches
          real MIDI files more often than our 30-second estimate (74% vs 67%). The re-rank uses it
          too, so 0.83 shows the re-rank doing its job.
        </p>
      </Reveal>
      <Reveal i={4} className="stats stats--col">
        <Stat
          value={`${pct(robustness.phone.frozen)} → ${pct(robustness.phone.final)}`}
          label="of 10-second clips with a simulated phone-speaker sound found their own song in the top 10"
        />
        <Stat
          value={`${pct(robustness.all.frozen)} → ${pct(robustness.all.final)}`}
          label="with simulated noise, room echo and phone speaker all at once"
          tone="iris"
        />
        <Stat
          value="0.48 → 0.57"
          label="genre classifier accuracy on the vectors, unseen artists (frozen MERT → head v2)"
          tone="lavender"
        />
      </Reveal>
    </SlideFrame>
  );
}
