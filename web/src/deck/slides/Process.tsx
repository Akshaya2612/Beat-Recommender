import { Reveal, SlideFrame, useNav } from '../SlideKit';

const STEPS = [
  ['Goal', 'Find songs that sound alike from audio alone', 'goal'],
  ['Understand the data', 'Embeat: size, quality, structure, limits', 'data'],
  ['Build the data', 'Crawl audio, link lyrics and MIDI', 'augment'],
  ['Model', 'MERT embeddings and a trained groove head', 'model'],
  ['Evaluate', 'Unseen artists, noisy microphone, shortcuts', 'results'],
  ['Deploy', 'Hugging Face Space and this website', 'architecture'],
] as const;

export function ProcessSlide() {
  const go = useNav();
  return (
    <SlideFrame
      kicker="The process"
      title="From a question to a working demo in six steps"
      lede="The data mining cycle we followed. Click a step to jump to it."
      layout="stack"
    >
      <div className="process">
        <div className="process__line" aria-hidden="true" />
        {STEPS.map(([name, text, id], i) => (
          <Reveal key={name} i={3 + i} className="process__step">
            <button
              type="button"
              className="process__button"
              onClick={() => {
                go(id);
              }}
            >
              <span className="process__n mono">{i + 1}</span>
              <strong className="process__name">{name}</strong>
              <span className="process__text">{text}</span>
            </button>
          </Reveal>
        ))}
      </div>
    </SlideFrame>
  );
}
