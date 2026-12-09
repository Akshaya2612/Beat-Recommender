import type { CSSProperties } from 'react';
import '../styles/tailwind.css';
import { LogoMark } from '../components/icons';
import { go, HOME_PATH, route } from '../router';
import { NavContext, SlideProvider } from './SlideKit';
import { SLIDES } from './slides';
import { useDeck } from './useDeck';
import './theme.css';
import './deck.css';
import './slides.css';

const exit = () => {
  go(HOME_PATH);
};

/** The presentation: one full-screen slide at a time, moved with keys, wheel, swipe or the rail. */
export default function Deck() {
  const { index, visits, goTo } = useDeck(SLIDES.length, exit);
  const goToId = (id: string) => {
    goTo(SLIDES.findIndex((s) => s.id === id));
  };

  return (
    <div className="deck" role="region" aria-roledescription="carousel" aria-label="Presentation">
      <div className="deck__bar">
        <a className="deck__brand" href={HOME_PATH} onClick={route}>
          <LogoMark width={20} height={20} />
          Beat Recommender
        </a>
        <button type="button" className="deck__exit" onClick={exit}>
          Back to the demo <kbd>Esc</kbd>
        </button>
      </div>

      <NavContext.Provider value={goToId}>
        <div className="deck__track" style={{ '--i': index } as CSSProperties}>
          {SLIDES.map(({ id, Slide }, i) => (
            <section
              key={id}
              className="slide"
              data-active={i === index}
              aria-hidden={i !== index}
              aria-roledescription="slide"
              aria-label={`${i + 1} of ${SLIDES.length}`}
              inert={i !== index}
            >
              <SlideProvider value={{ active: i === index, visit: visits[i] ?? 0, number: i + 1 }}>
                <Slide />
              </SlideProvider>
            </section>
          ))}
        </div>
      </NavContext.Provider>

      <nav className="deck__rail" aria-label="Slides">
        {SLIDES.map(({ id, title }, i) => (
          <button
            key={id}
            type="button"
            className="deck__dot"
            aria-label={`Slide ${i + 1}: ${title}`}
            aria-current={i === index ? 'step' : undefined}
            onClick={(e) => {
              goTo(i);
              e.currentTarget.blur();
            }}
          />
        ))}
      </nav>

      <div className="deck__controls">
        <span className="deck__hint mono">Space · Enter · ↓ next</span>
      </div>
    </div>
  );
}
