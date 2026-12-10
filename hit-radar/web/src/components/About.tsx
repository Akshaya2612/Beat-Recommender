import { m, stagger, type Variants } from 'motion/react';
import { REPO_URL } from '../config';
import './About.css';

const group: Variants = {
  hidden: {},
  show: { transition: { delayChildren: stagger(0.12) } },
};
const rise: Variants = {
  hidden: { opacity: 0, y: 28 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8, ease: [0.22, 1, 0.36, 1] } },
};

export function About() {
  return (
    <m.section
      id="about"
      className="about"
      aria-labelledby="about-title"
      variants={group}
      initial="hidden"
      whileInView="show"
      viewport={{ once: true, amount: 0.25 }}
    >
      <m.h2 id="about-title" className="about__title" variants={rise}>
        About this project
      </m.h2>
      <div className="about__grid">
        <m.div variants={rise}>
          <h3>A class project</h3>
          <p>
            Built for Fundamentals of Machine Learning (UW MSIS 510). It is non-commercial research
            and education work, not a product.
          </p>
        </m.div>
        <m.div variants={rise}>
          <h3>How it matches</h3>
          <p>
            Audio embeddings from MERT and CLAP turn your clip into numbers. We look for the nearest
            songs among about 94,000 tracks, then lets tempo re-rank the closest ones with the
            slider.
          </p>
        </m.div>
        <m.div variants={rise}>
          <h3>Your clip</h3>
          <p>
            It is sent to a public Hugging Face Space to compute the match. This page does not store
            it. Previews play through Spotify&apos;s own embedded player.
          </p>
        </m.div>
      </div>
      <m.p className="about__links" variants={rise}>
        <a href={REPO_URL} target="_blank" rel="noreferrer">
          Source on GitHub
        </a>
        <span aria-hidden="true">·</span>
        Datasets keep their own licenses (embeat and GigaMIDI are CC BY-NC 4.0).
      </m.p>
    </m.section>
  );
}
