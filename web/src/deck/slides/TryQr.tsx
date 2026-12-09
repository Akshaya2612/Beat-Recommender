import { Reveal, useSlide } from '../SlideKit';

const DEMO_URL = 'https://akshayagpt-beat-recommender.hf.space/';
const QR_SRC = `${import.meta.env.BASE_URL}deck/demo-qr.svg`;

/** Last slide: a QR code so the audience can try the demo on their own phones. */
export function TryQrSlide() {
  const { number } = useSlide();
  return (
    <div className="slide__inner try">
      <div className="tryqr">
        <div className="try__block">
          <Reveal>
            <p className="slide__kicker mono">{String(number).padStart(2, '0')} · Try it</p>
          </Reveal>
          <Reveal i={1}>
            <h2 className="slide__title">Play a song you love. Hear what sounds like it.</h2>
          </Reveal>
          <Reveal i={2}>
            <p className="slide__lede">
              Scan the code, play a song near your phone for 10 to 15 seconds, and see its ten
              closest-sounding songs, and how popular each one is.
            </p>
          </Reveal>
          <Reveal i={3}>
            <a className="tryqr__url mono" href={DEMO_URL} target="_blank" rel="noreferrer">
              akshayagpt-beat-recommender.hf.space
            </a>
          </Reveal>
        </div>
        <Reveal i={3} className="tryqr__code">
          <img src={QR_SRC} alt={`QR code for the demo: ${DEMO_URL}`} />
        </Reveal>
      </div>
    </div>
  );
}
