import { AnimatePresence, m } from 'motion/react';
import { useCallback, useEffect, useState } from 'react';
import { Header } from './components/Header';
import { PlayerDock } from './components/PlayerDock';
import { Results } from './components/Results';
import { Studio } from './components/Studio';
import { DEFAULT_GROOVE } from './config';
import { useRecorder } from './hooks/useRecorder';
import { useSearch } from './hooks/useSearch';
import { useSpotify } from './hooks/useSpotify';
import { useSpotifyPlayer } from './hooks/useSpotifyPlayer';
import { warmUp } from './lib/searchClient';
import { clearStashedResult } from './lib/session';
import type { Clip } from './types';
import './App.css';

export function App() {
  const [clip, setClip] = useState<Clip | null>(null);
  const [groove, setGroove] = useState(DEFAULT_GROOVE);
  const search = useSearch();
  const spotify = useSpotify();
  const player = useSpotifyPlayer();
  const recorder = useRecorder(setClip);

  useEffect(() => {
    clearStashedResult(); // results restored after Spotify sign-in are consumed once
    warmUp(); // wake the Space while the user records
  }, []);

  const { start, stop, recording } = recorder;
  const toggleRecording = useCallback(() => {
    if (recording) stop();
    else {
      setClip(null);
      void start();
    }
  }, [recording, start, stop]);

  const { run, reset } = search;
  const runSearch = useCallback(() => {
    if (clip) void run(clip, groove);
  }, [clip, groove, run]);

  const newSearch = useCallback(() => {
    reset();
    setClip(null);
  }, [reset]);

  const { state } = search;
  const result = state.status === 'success' ? state.result : null;
  const firstTrackId = result?.tracks[0]?.id;
  const { preload } = player;
  useEffect(() => {
    if (firstTrackId) preload(firstTrackId);
  }, [firstTrackId, preload]);

  const hasResult = result !== null;
  useEffect(() => {
    window.scrollTo({ top: 0 }); // the view swaps between studio and results; start each at the top
  }, [hasResult]);

  const connect = useCallback(() => {
    spotify.connect(result);
  }, [spotify, result]);

  return (
    <>
      <Header
        spotify={{ enabled: spotify.enabled, signedIn: spotify.signedIn, onConnect: connect }}
      />
      <main className="app">
        <AnimatePresence mode="wait" initial={false}>
          {result ? (
            <m.div
              key="results"
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <Results
                result={result}
                currentTrackId={player.currentId}
                playing={player.playing}
                onPlay={player.toggle}
                spotify={{
                  enabled: spotify.enabled,
                  signedIn: spotify.signedIn,
                  saves: spotify.saves,
                }}
                onSave={(id) => {
                  void spotify.save(id);
                }}
                onConnect={connect}
                onReset={newSearch}
              />
              {spotify.message ? <p className="app__error">{spotify.message}</p> : null}
            </m.div>
          ) : (
            <m.div
              key="studio"
              className="app__intro"
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.3 }}
            >
              <div className="app__copy">
                <h1 className="app__title">Find songs that sound like what you hear.</h1>
                <p className="app__lede">
                  Hold your device near the speaker for ten seconds, or upload a clip. The match
                  comes from the audio itself, not the title.
                </p>
              </div>
              <Studio
                recording={recorder.recording}
                seconds={recorder.seconds}
                levelsRef={recorder.levelsRef}
                micError={recorder.error}
                clip={clip}
                searching={state.status === 'searching'}
                groove={groove}
                onGrooveChange={setGroove}
                onToggleRecording={toggleRecording}
                onFile={(file) => {
                  setClip({ blob: file, name: file.name, source: 'file', seconds: null });
                }}
                onClearClip={() => {
                  setClip(null);
                }}
                onSearch={runSearch}
              />
              {state.status === 'error' ? (
                <p className="app__error" role="alert">
                  {state.message}
                </p>
              ) : null}
            </m.div>
          )}
        </AnimatePresence>
      </main>

      <footer className="footer">
        Class project for UW MSIS 510, non-commercial. Your clip is sent to a public Hugging Face
        Space to compute the match; previews play through Spotify&apos;s embedded player.
      </footer>
      <PlayerDock hostRef={player.hostRef} open={player.currentId !== null} error={player.error} />
    </>
  );
}
