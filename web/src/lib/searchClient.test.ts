import { afterEach, describe, expect, it, vi } from 'vitest';
import { SearchDisabledError } from './errors';
import { searchSimilar, warmUp } from './searchClient';

// VITE_SEARCH_ENABLED is not set in tests, which is exactly the "switched off" build.
describe('search switched off', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('refuses to search and never touches the network', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    const clip = { blob: new Blob(['x']), name: 'clip', source: 'file' as const, seconds: null };

    await expect(searchSimilar(clip, 0.5)).rejects.toBeInstanceOf(SearchDisabledError);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it('does not warm up the Space either', () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch');
    expect(() => {
      warmUp();
    }).not.toThrow();
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
