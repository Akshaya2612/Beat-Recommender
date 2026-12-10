import type { SearchResult } from '../types';

const KEY = 'hr.results';

/**
 * Signing in to Spotify leaves the page and comes back, which would wipe the results.
 * Keep them in sessionStorage across that round trip only.
 */
export function stashResult(result: SearchResult): void {
  sessionStorage.setItem(KEY, JSON.stringify(result));
}

export function readStashedResult(): SearchResult | null {
  const raw = sessionStorage.getItem(KEY);
  return raw ? (JSON.parse(raw) as SearchResult) : null;
}

export function clearStashedResult(): void {
  sessionStorage.removeItem(KEY);
}
