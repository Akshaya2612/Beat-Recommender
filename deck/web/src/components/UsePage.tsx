import { m, stagger, type Variants } from 'motion/react';
import { useEffect } from 'react';
import { REPO_URL } from '../config';
import { Header } from './Header';
import './UsePage.css';

const group: Variants = { hidden: {}, show: { transition: { delayChildren: stagger(0.08) } } };
const rise: Variants = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: [0.22, 1, 0.36, 1] } },
};

const NOTES = [
  [
    'What it is for',
    'A coursework project for UW MSIS 510, Fundamentals of Machine Learning. It shows how to find songs that sound alike from the audio itself. It is non-commercial research and education work, not a product, and it is not affiliated with Spotify, Deezer or Hugging Face.',
  ],
  [
    'Rights',
    'Non-commercial use only: embeat and GigaMIDI are licensed for research (CC BY-NC 4.0), and every dataset keeps its own license. Audio previews are kept in private storage and are never redistributed or published.',
  ],
  [
    'How it matches',
    'Audio embeddings from MERT and CLAP turn your clip into numbers. We look for the nearest songs among about 94,000 tracks, then let tempo re-rank the closest ones with the slider.',
  ],
  [
    'Your clip',
    'It is sent to a public Hugging Face Space to compute the match. This site does not store it. Previews play through Spotify’s own embedded player.',
  ],
  [
    'Credits',
    'Data: embeat, GigaMIDI, Million Song Dataset, Lakh MIDI, Genius lyrics, Deezer previews. Models: MERT and CLAP. Charts: Bklit.',
  ],
] as const;

/** `/use-of-this-project`: purpose, rights, how the demo works and credits, in one place. */
export function UsePage() {
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, []);
  return (
    <>
      <Header spotify={{ enabled: false, signedIn: false, onConnect: () => undefined }} />
      <main className="use">
        <m.div className="use__inner" variants={group} initial="hidden" animate="show">
          <m.p className="use__kicker mono" variants={rise}>
            Use of this project
          </m.p>
          <m.h1 className="use__title" variants={rise}>
            Purpose, rights and credits
          </m.h1>
          <div className="use__grid">
            {NOTES.map(([title, text]) => (
              <m.section key={title} className="use__note" variants={rise}>
                <h2>{title}</h2>
                <p>{text}</p>
              </m.section>
            ))}
            <m.section className="use__note" variants={rise}>
              <h2>Source</h2>
              <p>
                <a href={REPO_URL} target="_blank" rel="noreferrer">
                  Source on GitHub
                </a>
              </p>
            </m.section>
          </div>
          <m.p className="use__foot mono" variants={rise}>
            © 2026 Beat Recommender team
          </m.p>
        </m.div>
      </main>
    </>
  );
}
