import { describe, expect, it } from 'vitest';
import { NoResultsError, parseResults } from './parseResults';

// Mirrors card() and render() in the Space's app.py.
const card = (rank: number, id: string, extra = '') => `
  <div style="border:1px solid #8884;border-radius:12px;padding:10px 12px;margin:8px 0">
    <div style="display:flex;justify-content:space-between;gap:8px">
      <div><b>${String(rank)}. Song &amp; ${String(rank)}</b><br><span style="opacity:.75">Some Artist</span>
           <br><span style="opacity:.6;font-size:.9em">pop, dance pop · 2019</span></div>
      <div style="text-align:right;font-size:.9em;white-space:nowrap"><b>128 BPM</b>${extra}<br>
           <span style="opacity:.7">similarity 0.87</span></div>
    </div>
    <iframe src="https://open.spotify.com/embed/track/${id}" width="100%" height="80"></iframe>
  </div>`;

const ID_A = '4uLU6hMCjMI75M1A2tKUQC';
const ID_B = '7qiZfU4dY1lWllzX7mPBI3';

describe('parseResults', () => {
  const html =
    "<div style='font-size:1.1em'>Your clip: <b>~124 BPM</b> · 7/10 matches share its tempo (or half/double)</div>" +
    "<p style='opacity:.65'>Matched 2 ten-second slices against 94,000 songs.</p>" +
    card(1, ID_A, " <span style='background:#2e7d3233'>✓ same tempo</span>") +
    card(2, ID_B);

  it('reads tracks, tempo and the clip summary', () => {
    const result = parseResults(html);
    expect(result.tracks).toHaveLength(2);
    expect(result.clipBpm).toBe(124);
    expect(result.tempoMatches).toBe(7);
    expect(result.footnote).toContain('94,000 songs');
    expect(result.tracks[0]).toEqual({
      id: ID_A,
      rank: 1,
      name: 'Song & 1',
      artist: 'Some Artist',
      genre: 'pop, dance pop',
      year: 2019,
      bpm: 128,
      tempoRelation: 'same tempo',
      similarity: 0.87,
    });
    expect(result.tracks[1]?.tempoRelation).toBeNull();
  });

  it('ignores cards whose Spotify ID is not 22 safe characters', () => {
    const bad = card(1, '"><script>x</script>');
    expect(() => parseResults(bad)).toThrow(NoResultsError);
  });

  it("turns the Space's plain messages into NoResultsError", () => {
    expect(() => parseResults('<p>That clip is 2.1 s. Record at least 4 seconds.</p>')).toThrow(
      'Record at least 4 seconds',
    );
  });
});
