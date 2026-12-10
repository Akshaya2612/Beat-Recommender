import { useCallback, useEffect, useRef, useState } from 'react';
import { MAX_CLIP_SECONDS, MIN_CLIP_SECONDS } from '../config';
import type { Clip } from '../types';

const MIME_CANDIDATES = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg'];

interface Session {
  recorder: MediaRecorder;
  stream: MediaStream;
  context: AudioContext;
  startedAt: number;
  timer: number;
  frame: number;
}

function describeMicError(error: unknown): string {
  if (error instanceof DOMException && error.name === 'NotAllowedError') {
    return 'Microphone access was blocked. Allow it in the browser, or upload a file instead.';
  }
  if (error instanceof DOMException && error.name === 'NotFoundError') {
    return 'No microphone found. Upload a file instead.';
  }
  return 'The microphone could not be started.';
}

/**
 * Records from the microphone. `levelsRef` holds live frequency data for the visualizer; it is a
 * ref (not state) because it changes 60 times a second and must not re-render React.
 */
export function useRecorder(onClip: (clip: Clip) => void) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const levelsRef = useRef<Uint8Array<ArrayBuffer> | null>(null);
  const sessionRef = useRef<Session | null>(null);

  const onClipRef = useRef(onClip);
  useEffect(() => {
    onClipRef.current = onClip;
  });

  const teardown = useCallback(() => {
    const session = sessionRef.current;
    if (!session) return;
    sessionRef.current = null;
    window.clearInterval(session.timer);
    cancelAnimationFrame(session.frame);
    session.stream.getTracks().forEach((track) => {
      track.stop();
    });
    void session.context.close();
    levelsRef.current?.fill(0);
    levelsRef.current = null;
    setRecording(false);
  }, []);

  const stop = useCallback(() => {
    const recorder = sessionRef.current?.recorder;
    if (recorder && recorder.state !== 'inactive') recorder.stop();
  }, []);

  const start = useCallback(async () => {
    if (sessionRef.current) return;
    setError(null);
    setSeconds(0);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MIME_CANDIDATES.find((type) => MediaRecorder.isTypeSupported(type));
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      const chunks: Blob[] = [];

      const context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 128;
      analyser.smoothingTimeConstant = 0.7;
      context.createMediaStreamSource(stream).connect(analyser);
      const levels = new Uint8Array(analyser.frequencyBinCount);
      levelsRef.current = levels;

      const startedAt = performance.now();
      const session: Session = { recorder, stream, context, startedAt, timer: 0, frame: 0 };
      const pump = () => {
        analyser.getByteFrequencyData(levels);
        session.frame = requestAnimationFrame(pump);
      };
      session.frame = requestAnimationFrame(pump);
      session.timer = window.setInterval(() => {
        const elapsed = (performance.now() - startedAt) / 1000;
        setSeconds(Math.floor(elapsed));
        if (elapsed >= MAX_CLIP_SECONDS) stop();
      }, 250);
      sessionRef.current = session;

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data);
      };
      recorder.onstop = () => {
        const length = (performance.now() - startedAt) / 1000;
        teardown();
        if (length < MIN_CLIP_SECONDS) {
          setError(
            `That was only ${length.toFixed(1)} s. Record at least ${String(MIN_CLIP_SECONDS)} s.`,
          );
          return;
        }
        onClipRef.current({
          blob: new Blob(chunks, { type: recorder.mimeType || 'audio/webm' }),
          name: 'Recording',
          source: 'mic',
          seconds: length,
        });
      };
      recorder.start();
      setRecording(true);
    } catch (cause) {
      teardown();
      setError(describeMicError(cause));
    }
  }, [stop, teardown]);

  // Release the microphone if the component goes away mid-recording.
  useEffect(() => teardown, [teardown]);

  return { recording, seconds, error, levelsRef, start, stop };
}
