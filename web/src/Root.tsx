import { lazy, Suspense, useSyncExternalStore } from 'react';
import { flushSync } from 'react-dom';
import { App } from './App';
import { UsePage } from './components/UsePage';
import { currentPage, inPresentation } from './router';

// The presentation (and the chart library it needs) is only downloaded when it is opened.
const loadDeck = () => import('./deck/Deck');
const Deck = lazy(loadDeck);

const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/**
 * Route changes cross-fade through the View Transitions API. The deck is fetched while the old
 * page is still frozen on screen, so there is never a blank frame in between.
 */
function subscribe(onChange: () => void) {
  const onRoute = () => {
    if (!('startViewTransition' in document) || reducedMotion()) {
      onChange();
      return;
    }
    document.startViewTransition(async () => {
      if (inPresentation()) await loadDeck();
      flushSync(onChange);
    });
  };
  window.addEventListener('popstate', onRoute);
  return () => {
    window.removeEventListener('popstate', onRoute);
  };
}

/** Path routing: the demo is the default, `/presentation` opens the slide deck. */
export function Root() {
  const page = useSyncExternalStore(subscribe, currentPage);
  if (page === 'presentation') {
    return (
      <Suspense fallback={null}>
        <Deck />
      </Suspense>
    );
  }
  return page === 'use' ? <UsePage /> : <App />;
}
