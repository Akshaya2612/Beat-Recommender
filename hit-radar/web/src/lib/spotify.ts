import { SPOTIFY_CLIENT_ID } from '../config';
import { spotifyTrackUri } from './format';

const AUTHORIZE_URL = 'https://accounts.spotify.com/authorize';
const TOKEN_URL = 'https://accounts.spotify.com/api/token';
const LIBRARY_URL = 'https://api.spotify.com/v1/me/library';
const SCOPE = 'user-library-modify';

const STORE = {
  verifier: 'hr.spotify.verifier',
  state: 'hr.spotify.state',
  token: 'hr.spotify.token',
} as const;

interface StoredToken {
  accessToken: string;
  expiresAt: number;
}

export class SpotifyAuthError extends Error {}

export const spotifyEnabled = SPOTIFY_CLIENT_ID !== '';

/** Must match a redirect URI registered in the Spotify dashboard. */
const redirectUri = () => `${window.location.origin}${import.meta.env.BASE_URL}`;

function base64Url(bytes: Uint8Array): string {
  return btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '');
}

const randomString = () => base64Url(crypto.getRandomValues(new Uint8Array(32)));

export function getAccessToken(): string | null {
  const raw = sessionStorage.getItem(STORE.token);
  if (!raw) return null;
  const token = JSON.parse(raw) as StoredToken;
  return token.expiresAt > Date.now() ? token.accessToken : null;
}

/** Authorization Code flow with PKCE: public client, no secret in the page. */
export async function beginLogin(): Promise<void> {
  const verifier = randomString();
  const state = randomString();
  sessionStorage.setItem(STORE.verifier, verifier);
  sessionStorage.setItem(STORE.state, state);

  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
  const params = new URLSearchParams({
    client_id: SPOTIFY_CLIENT_ID,
    response_type: 'code',
    redirect_uri: redirectUri(),
    scope: SCOPE,
    state,
    code_challenge_method: 'S256',
    code_challenge: base64Url(new Uint8Array(digest)),
  });
  window.location.assign(`${AUTHORIZE_URL}?${params.toString()}`);
}

async function completeLogin(): Promise<void> {
  const params = new URLSearchParams(window.location.search);
  const code = params.get('code');
  if (!code && !params.has('error')) return;

  // Drop ?code=... from the address bar whether or not the exchange works.
  window.history.replaceState(null, '', window.location.pathname);

  const verifier = sessionStorage.getItem(STORE.verifier);
  const expectedState = sessionStorage.getItem(STORE.state);
  sessionStorage.removeItem(STORE.verifier);
  sessionStorage.removeItem(STORE.state);
  if (!code || !verifier || params.get('state') !== expectedState) return;

  const response = await fetch(TOKEN_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      code,
      redirect_uri: redirectUri(),
      client_id: SPOTIFY_CLIENT_ID,
      code_verifier: verifier,
    }),
  });
  if (!response.ok) return;
  const body = (await response.json()) as { access_token: string; expires_in: number };
  const token: StoredToken = {
    accessToken: body.access_token,
    expiresAt: Date.now() + body.expires_in * 1000 - 60_000,
  };
  sessionStorage.setItem(STORE.token, JSON.stringify(token));
}

/**
 * Runs once per page load, at import time. A module-level promise (not an effect) so React
 * StrictMode cannot exchange the one-time code twice.
 */
export const loginReady: Promise<void> = spotifyEnabled
  ? completeLogin().catch(() => undefined)
  : Promise.resolve();

export async function saveTrack(id: string): Promise<void> {
  const token = getAccessToken();
  if (!token) throw new SpotifyAuthError('Connect Spotify first.');

  const url = `${LIBRARY_URL}?${new URLSearchParams({ uris: spotifyTrackUri(id) }).toString()}`;
  const response = await fetch(url, {
    method: 'PUT',
    headers: { Authorization: `Bearer ${token}` },
  });
  if (response.status === 401) {
    sessionStorage.removeItem(STORE.token);
    throw new SpotifyAuthError('Your Spotify session expired. Connect again.');
  }
  if (!response.ok) throw new Error(`Spotify answered ${String(response.status)}.`);
}
