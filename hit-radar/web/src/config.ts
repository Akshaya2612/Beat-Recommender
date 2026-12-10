/** Public Hugging Face Space that runs the audio model. No secrets are needed to call it. */
export const SPACE_ID = 'akshayaGPT/beat-recommender';

/**
 * Master switch for every call to the Space. Off unless the build sets VITE_SEARCH_ENABLED=true,
 * so a missing variable can never expose it by accident.
 */
export const SEARCH_ENABLED = import.meta.env.VITE_SEARCH_ENABLED === 'true';

/** The Space rejects clips under 4 s; 10-15 s works best. */
export const MIN_CLIP_SECONDS = 4;
export const MAX_CLIP_SECONDS = 30;

/** How strongly tempo re-ranks the closest-sounding songs: 0 = sound only, TEMPO_MAX = tempo decides. */
export const DEFAULT_TEMPO = 0.15;
export const TEMPO_MAX = 0.4;

/** Optional. Without it the "Add to Spotify" button falls back to a plain link. */
export const SPOTIFY_CLIENT_ID = import.meta.env.VITE_SPOTIFY_CLIENT_ID?.trim() ?? '';

export const REPO_URL = 'https://github.com/Thiago-whatever/hit-radar';
