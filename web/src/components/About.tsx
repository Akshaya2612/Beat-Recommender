import { REPO_URL } from '../config';
import './About.css';

export function About() {
  return (
    <section id="about" className="about" aria-labelledby="about-title">
      <h2 id="about-title" className="about__title">
        About this project
      </h2>
      <div className="about__grid">
        <div>
          <h3>A class project</h3>
          <p>
            Built for Intro to Machine Learning (UW MSIS 510). It is non-commercial research and
            education work, not a product.
          </p>
        </div>
        <div>
          <h3>How it matches</h3>
          <p>
            Audio embeddings from MERT and CLAP turn your clip into numbers. We look for the nearest
            songs among about 94,000 tracks, mixing overall style with rhythmic groove.
          </p>
        </div>
        <div>
          <h3>Your clip</h3>
          <p>
            It is sent to a public Hugging Face Space to compute the match. This page does not store
            it. Previews play through Spotify&apos;s own embedded player.
          </p>
        </div>
      </div>
      <p className="about__links">
        <a href={REPO_URL} target="_blank" rel="noreferrer">
          Source on GitHub
        </a>
        <span aria-hidden="true">·</span>
        Datasets keep their own licenses (embeat and GigaMIDI are CC BY-NC 4.0).
      </p>
    </section>
  );
}
