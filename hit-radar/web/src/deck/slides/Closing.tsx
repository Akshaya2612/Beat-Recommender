import { HOME_PATH, route } from '../../router';
import { Reveal, useSlide } from '../SlideKit';

const NOTES = [
  [
    'What it is for',
    'A coursework project for UW MSIS 510, Fundamentals of Machine Learning. It shows how to find songs that sound alike from the audio itself. It is not a product, and it is not affiliated with Spotify, Deezer or Hugging Face.',
  ],
  [
    'Rights',
    'Non-commercial use only: embeat and GigaMIDI are licensed for research. Audio previews are kept in private storage and are never redistributed or published.',
  ],
  [
    'Credits',
    'Data: embeat, GigaMIDI, Million Song Dataset, Lakh MIDI, Genius lyrics, Deezer previews. Models: MERT and CLAP. Charts: Bklit.',
  ],
] as const;

export function TrySlide() {
  const { number } = useSlide();
  return (
    <div className="slide__inner try">
      <div className="try__block">
        <Reveal>
          <p className="slide__kicker mono">{String(number).padStart(2, '0')} · Try it</p>
        </Reveal>
        <Reveal i={1}>
          <h2 className="slide__title">Hear it for yourself</h2>
        </Reveal>
        <Reveal i={2}>
          <p className="slide__lede">
            Play a hit you know: see what sounds like it, and how much less those songs are played.
            Then play a song almost nobody has heard. With no plays and no history, it still finds
            its neighbours by sound.
          </p>
        </Reveal>
        <Reveal i={3} className="try__cta">
          <a className="try__link" href={HOME_PATH} onClick={route}>
            Open the demo <span aria-hidden="true">→</span>
          </a>
        </Reveal>
      </div>
    </div>
  );
}

export function ClosingSlide() {
  const { number } = useSlide();
  return (
    <div className="slide__inner try">
      <div className="try__block closing">
        <div className="closing__head">
          <Reveal>
            <p className="slide__kicker mono">
              {String(number).padStart(2, '0')} · Use of this project
            </p>
          </Reveal>
          <Reveal i={1}>
            <h2 className="slide__title">Purpose, rights and credits</h2>
          </Reveal>
        </div>
        <div className="closing__notes">
          {NOTES.map(([title, text], i) => (
            <Reveal key={title} i={2 + i} className="closing__note">
              <h3>{title}</h3>
              <p>{text}</p>
            </Reveal>
          ))}
        </div>
        <Reveal i={5} className="closing__foot">
          <p className="mono">© 2026 Beat Recommender team</p>
        </Reveal>
      </div>
    </div>
  );
}
