import { describe, expect, it } from 'vitest';
import { SearchDisabledError, describeSearchError } from './errors';
import { NoResultsError } from './parseResults';

describe('describeSearchError', () => {
  it('explains the ZeroGPU quota in plain English', () => {
    const raw = new Error(
      'You have exceeded your ZeroGPU runs limit. Authenticate with a Hugging Face token for more quota',
    );
    const failure = describeSearchError(raw);
    expect(failure.title).toBe('Daily limit reached');
    expect(failure.detail).toContain('try again tomorrow');
    expect(failure.detail).not.toContain('Authenticate');
  });

  it('also recognises plain objects, which the Gradio client sometimes throws', () => {
    expect(describeSearchError({ message: 'ZeroGPU quota exceeded' }).title).toBe(
      'Daily limit reached',
    );
  });

  it("passes the Space's own message through when the clip is unusable", () => {
    const failure = describeSearchError(new NoResultsError('That clip is 2.1 s.'));
    expect(failure).toEqual({ title: 'Nothing to match', detail: 'That clip is 2.1 s.' });
  });

  it('says the demo is paused when search is switched off', () => {
    expect(describeSearchError(new SearchDisabledError()).title).toBe('Search is paused');
  });

  it('falls back to a generic message', () => {
    expect(describeSearchError(undefined).detail).toContain('try again');
  });
});
