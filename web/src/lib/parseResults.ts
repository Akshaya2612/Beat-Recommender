import type { SearchResult, TempoRelation, Track } from '../types';

/** The Space answered with a plain message (clip too short, nothing found) instead of results. */
export class NoResultsError extends Error {}

const TRACK_ID = /\/embed\/track\/([A-Za-z0-9]{22})/;
const TEMPO_RELATION = /✓\s*(same tempo|half-time|double-time)/;

/**
 * The Space returns an HTML fragment, not JSON. We read it with DOMParser (which never runs
 * scripts) and keep only plain text and the Spotify ID, so none of its markup reaches the page.
 * If the Space changes its markup, `parseResults.test.ts` is the first place this will fail.
 */
export function parseResults(html: string): SearchResult {
  const doc = new DOMParser().parseFromString(html, 'text/html');
  const tracks = [...doc.querySelectorAll('iframe')].flatMap((frame) => {
    const track = parseCard(frame);
    return track ? [track] : [];
  });

  const text = doc.body.textContent;
  if (tracks.length === 0) {
    throw new NoResultsError(text.trim() || 'The model did not return any songs.');
  }

  const clipBpm = /~(\d+)\s*BPM/.exec(text)?.[1];
  const shared = /(\d+)\/\d+ matches share/.exec(text)?.[1];
  return {
    tracks,
    clipBpm: clipBpm ? Number(clipBpm) : null,
    tempoMatches: shared ? Number(shared) : null,
    footnote: doc.querySelector('body > p')?.textContent.trim() ?? null,
  };
}

function parseCard(frame: HTMLIFrameElement): Track | null {
  const id = TRACK_ID.exec(frame.getAttribute('src') ?? '')?.[1];
  const left = frame.parentElement?.firstElementChild?.firstElementChild;
  const right = left?.nextElementSibling;
  const title = /^(\d+)\.\s*(.*)$/s.exec(left?.querySelector('b')?.textContent ?? '');
  if (!id || !left || !right || !title) return null;

  const [artist = '', meta = ''] = [...left.querySelectorAll('span')].map((s) => s.textContent);
  const details = meta.split('·').map((part) => part.trim());
  const year = details.find((part) => /^\d{4}$/.test(part));
  const genre = details.filter((part) => part && part !== year).join(', ');

  const rightText = right.textContent;
  const bpm = /(\d+)\s*BPM/.exec(rightText)?.[1];
  const similarity = /similarity\s*(-?\d*\.?\d+)/.exec(rightText)?.[1];

  return {
    id,
    rank: Number(title[1]),
    name: title[2] ?? '',
    artist,
    genre: genre || null,
    year: year ? Number(year) : null,
    bpm: bpm ? Number(bpm) : null,
    tempoRelation: (TEMPO_RELATION.exec(rightText)?.[1] as TempoRelation | undefined) ?? null,
    similarity: similarity ? Number(similarity) : 0,
  };
}
