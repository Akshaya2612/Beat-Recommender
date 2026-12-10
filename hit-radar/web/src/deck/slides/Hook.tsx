import { Reveal, SlideFrame, Stat } from '../SlideKit';

export function HookSlide() {
  return (
    <SlideFrame
      kicker="Why we asked"
      title="Some artists sound like the biggest names around. Almost nobody hears them."
      lede="One of us keeps finding them by accident: in the background of a YouTube video, never on a playlist. Is that real, or just luck?"
    >
      <Reveal i={3} className="stats stats--col">
        <Stat value="≈106K" label="new tracks uploaded to streaming services every day in 2025" />
        <Stat value="93M of 202M" label="tracks were played 10 times or less in 2024" tone="iris" />
        <Stat
          value="≈87%"
          label="of tracks stayed under 1,000 plays in 2024, the line below which Spotify pays no royalties"
          tone="lavender"
        />
      </Reveal>
      <Reveal i={4} className="panel panel--note stack">
        <p className="panel__text">
          Being found decides whether an artist gets heard, and whether they get paid at all.
        </p>
        <p className="panel__text">
          So we asked a question we could test with data: if two songs sound alike, do they get the
          same attention?
        </p>
        <p className="panel__text mono hook__source">
          Sources: Luminate year-end music reports 2024 and 2025, via Music Business Worldwide.
        </p>
      </Reveal>
    </SlideFrame>
  );
}
