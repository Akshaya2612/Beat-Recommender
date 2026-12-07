import { Reveal, SlideFrame } from '../SlideKit';

const COLUMNS = [
  [
    'What we found',
    [
      'Metadata alone caps out: audio features barely predict popularity (0.16) and similarity is modest.',
      'Audio embeddings add a lot: genre agreement of the top-10 rises from 0.21 to 0.34 on unseen artists.',
      'A model can be right for the wrong reason, so the evaluation has to try to break it.',
    ],
  ],
  [
    'Limits',
    [
      'Genre labels come from the artist, not the track, and are a proxy for “sounds alike”.',
      'Previews are 30 seconds; Spotify features are estimates, not measurements.',
      'Data is non-commercial (CC BY-NC) and the audio cannot be shared.',
    ],
  ],
  [
    'Next',
    [
      'Identify the exact song first (AudD), then look up similar ones.',
      'Fall back to metadata search for songs outside the catalog.',
      'Run the blind listening test to measure what people actually hear.',
    ],
  ],
] as const;

export function ConclusionsSlide() {
  return (
    <SlideFrame
      kicker="Conclusions"
      title="Sounding alike is learnable, and measuring it is the hard part"
      layout="stack"
    >
      <div className="columns">
        {COLUMNS.map(([title, items], i) => (
          <Reveal key={title} i={2 + i} className="panel column">
            <h3 className="column__title">{title}</h3>
            <ul className="column__list">
              {items.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </Reveal>
        ))}
      </div>
    </SlideFrame>
  );
}
