import { useCallback, useEffect, useRef, useState } from 'react';
import { spotifyTrackUri } from '../lib/format';

// Minimal typing for the parts of Spotify's iFrame API we use.
interface EmbedController {
  loadUri: (uri: string) => void;
  play: () => void;
  togglePlay: () => void;
  destroy: () => void;
  addListener: (
    event: 'playback_update',
    callback: (e: { data: { isPaused: boolean } }) => void,
  ) => void;
}
interface IFrameApi {
  createController: (
    element: HTMLElement,
    options: { uri: string; width: string; height: number },
    callback: (controller: EmbedController) => void,
  ) => void;
}
declare global {
  interface Window {
    onSpotifyIframeApiReady?: (api: IFrameApi) => void;
  }
}

let apiPromise: Promise<IFrameApi> | null = null;

function loadApi(): Promise<IFrameApi> {
  apiPromise ??= new Promise<IFrameApi>((resolve, reject) => {
    window.onSpotifyIframeApiReady = resolve;
    const script = document.createElement('script');
    script.src = 'https://open.spotify.com/embed/iframe-api/v1';
    script.async = true;
    script.onerror = () => {
      apiPromise = null;
      reject(new Error('Spotify player could not be loaded.'));
    };
    document.head.append(script);
  });
  return apiPromise;
}

/**
 * One shared Spotify embed (the "dock") that plays whichever track was clicked last.
 * Attach `hostRef` to an empty element; Spotify replaces it with its iframe.
 */
export function useSpotifyPlayer() {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const controllerRef = useRef<EmbedController | null>(null);
  const creatingRef = useRef(false);
  /** Track the user asked for while the controller was still being created. */
  const wantedRef = useRef<string | null>(null);
  const [currentId, setCurrentId] = useState<string | null>(null);
  const [paused, setPaused] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const ensureController = useCallback((initialId: string) => {
    const host = hostRef.current;
    if (!host || controllerRef.current || creatingRef.current) return;
    creatingRef.current = true;
    const mount = document.createElement('div');
    host.replaceChildren(mount);
    loadApi()
      .then((api) => {
        api.createController(
          mount,
          { uri: spotifyTrackUri(initialId), width: '100%', height: 80 },
          (created) => {
            controllerRef.current = created;
            creatingRef.current = false;
            created.addListener('playback_update', (event) => {
              setPaused(event.data.isPaused);
            });
            const wanted = wantedRef.current;
            if (wanted) {
              created.loadUri(spotifyTrackUri(wanted));
              created.play();
            }
          },
        );
      })
      .catch((cause: unknown) => {
        creatingRef.current = false;
        wantedRef.current = null;
        setCurrentId(null);
        setError(cause instanceof Error ? cause.message : 'Spotify player failed.');
      });
  }, []);

  /**
   * Create the (hidden) player before the first click. Browsers only allow audio to start inside
   * a user gesture, so the click must be able to call play() immediately, not after a script loads.
   */
  const preload = useCallback(
    (trackId: string) => {
      ensureController(trackId);
    },
    [ensureController],
  );

  const toggle = useCallback(
    (trackId: string) => {
      setError(null);
      const controller = controllerRef.current;
      if (controller && trackId === currentId) {
        controller.togglePlay();
        return;
      }
      setCurrentId(trackId);
      if (controller) {
        controller.loadUri(spotifyTrackUri(trackId));
        controller.play();
        return;
      }
      wantedRef.current = trackId;
      ensureController(trackId);
    },
    [currentId, ensureController],
  );

  useEffect(
    () => () => {
      controllerRef.current?.destroy();
      controllerRef.current = null;
    },
    [],
  );

  return { hostRef, currentId, playing: currentId !== null && !paused, error, toggle, preload };
}
