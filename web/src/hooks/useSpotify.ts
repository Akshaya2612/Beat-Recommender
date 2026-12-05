import { useCallback, useEffect, useState } from 'react';
import {
  SpotifyAuthError,
  beginLogin,
  getAccessToken,
  loginReady,
  saveTrack,
  spotifyEnabled,
} from '../lib/spotify';
import { stashResult } from '../lib/session';
import type { SearchResult } from '../types';

export type SaveState = 'saving' | 'saved' | 'error';

/** Spotify sign-in and "add to library" state, kept apart from the search flow. */
export function useSpotify() {
  const [signedIn, setSignedIn] = useState(() => getAccessToken() !== null);
  const [saves, setSaves] = useState<Readonly<Record<string, SaveState>>>({});
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    void loginReady.then(() => {
      setSignedIn(getAccessToken() !== null);
    });
  }, []);

  const connect = useCallback((result: SearchResult | null) => {
    if (result) stashResult(result);
    void beginLogin();
  }, []);

  const save = useCallback(async (trackId: string) => {
    setMessage(null);
    setSaves((current) => ({ ...current, [trackId]: 'saving' }));
    try {
      await saveTrack(trackId);
      setSaves((current) => ({ ...current, [trackId]: 'saved' }));
    } catch (error) {
      setSaves((current) => ({ ...current, [trackId]: 'error' }));
      if (error instanceof SpotifyAuthError) setSignedIn(false);
      setMessage(error instanceof Error ? error.message : 'Spotify could not save that song.');
    }
  }, []);

  return { enabled: spotifyEnabled, signedIn, saves, message, connect, save };
}
