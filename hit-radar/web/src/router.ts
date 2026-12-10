import type { MouseEvent } from 'react';

/** Clean paths instead of `#/…`. The base is `/` in dev and `/hit-radar/` on GitHub Pages. */
export const HOME_PATH = import.meta.env.BASE_URL;
export const PRESENTATION_PATH = `${HOME_PATH}presentation`;

export const USE_PATH = `${HOME_PATH}use-of-this-project`;

const here = () => window.location.pathname.replace(/\/$/, '');
export const inPresentation = () => here() === PRESENTATION_PATH;
export const inUse = () => here() === USE_PATH;

/** Which page the address bar points at. */
export type Page = 'home' | 'presentation' | 'use';
export const currentPage = (): Page =>
  inPresentation() ? 'presentation' : inUse() ? 'use' : 'home';

export function go(path: string) {
  window.history.pushState(null, '', path);
  window.dispatchEvent(new PopStateEvent('popstate'));
}

/** `onClick` for an internal `<a href>`: navigate without a page load, keep new-tab clicks native. */
export function route(e: MouseEvent<HTMLAnchorElement>) {
  if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
  e.preventDefault();
  go(e.currentTarget.getAttribute('href') ?? HOME_PATH);
}
