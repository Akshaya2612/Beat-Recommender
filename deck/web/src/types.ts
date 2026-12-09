export type TempoRelation = 'same tempo' | 'half-time' | 'double-time';

export interface Track {
  /** Spotify track ID (22 characters). */
  id: string;
  rank: number;
  name: string;
  artist: string;
  genre: string | null;
  year: number | null;
  bpm: number | null;
  tempoRelation: TempoRelation | null;
  /** Cosine similarity reported by the model, roughly 0 to 1. */
  similarity: number;
}

export interface SearchResult {
  tracks: Track[];
  /** Tempo detected in the user's clip, if any. */
  clipBpm: number | null;
  /** How many of the results share the clip's tempo (or half/double). */
  tempoMatches: number | null;
  footnote: string | null;
}

/** Audio chosen by the user: a microphone recording or an uploaded file. */
export interface Clip {
  blob: Blob;
  name: string;
  source: 'mic' | 'file';
  /** Known for recordings only. */
  seconds: number | null;
}
