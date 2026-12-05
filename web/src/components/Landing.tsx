import { m, stagger, type Variants } from 'motion/react';
import { useState, type RefObject } from 'react';
import { SEARCH_ENABLED } from '../config';
import type { SearchFailure } from '../lib/errors';
import type { Clip } from '../types';
import { Controls } from './Controls';
import { Stage } from './Stage';
import type { VisualizerMode } from './Visualizer';
import './Landing.css';

interface LandingProps {
  recorder: {
    recording: boolean;
    seconds: number;
    error: string | null;
    levelsRef: RefObject<Uint8Array | null>;
  };
  clip: Clip | null;
  searching: boolean;
  failure: SearchFailure | null;
  groove: number;
  onGrooveChange: (value: number) => void;
  onToggleRecording: () => void;
  onFile: (file: File) => void;
  onClearClip: () => void;
  onSearch: () => void;
}

const EASE = [0.22, 1, 0.36, 1] as const;

const container: Variants = {
  hidden: {},
  show: { transition: { delayChildren: stagger(0.09, { startDelay: 0.1 }) } },
};
const rise: Variants = {
  hidden: { opacity: 0, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.6, ease: EASE } },
};
const word: Variants = {
  hidden: { opacity: 0, y: '0.45em', filter: 'blur(10px)' },
  show: { opacity: 1, y: 0, filter: 'blur(0px)', transition: { duration: 0.7, ease: EASE } },
};
const stage: Variants = {
  hidden: { opacity: 0, scale: 0.82 },
  show: { opacity: 1, scale: 1, transition: { duration: 1, ease: EASE } },
};

/** The entrance plays once per page load, not every time the user comes back from results. */
let introPlayed = false;

function Words({ text, className }: { text: string; className?: string }) {
  return (
    <span className={className}>
      {text.split(' ').map((part, index) => (
        <m.span key={`${part}-${String(index)}`} className="landing__word" variants={word}>
          {part}
        </m.span>
      ))}
    </span>
  );
}

export function Landing({ recorder, clip, searching, failure, ...actions }: LandingProps) {
  const [intro] = useState(() => {
    const first = !introPlayed;
    introPlayed = true;
    return first;
  });
  const mode: VisualizerMode = searching ? 'thinking' : recorder.recording ? 'listening' : 'idle';

  return (
    <m.section
      className="landing"
      variants={container}
      initial={intro ? 'hidden' : false}
      animate="show"
    >
      <div className="landing__copy">
        <m.p className="landing__eyebrow" variants={rise}>
          <span className="landing__dot" aria-hidden="true" />
          Audio-based song matching
        </m.p>
        <h1 className="landing__title">
          <Words text="Hear it." />
          <br />
          <Words text="Find more like it." className="landing__accent" />
        </h1>
        <m.p className="landing__lede" variants={rise}>
          Play a song near your mic or upload a clip. We match the sound itself, not the title.
        </m.p>
      </div>

      <m.div className="landing__stage" variants={stage}>
        <Stage
          mode={mode}
          levelsRef={recorder.levelsRef}
          recording={recorder.recording}
          searching={searching}
          paused={!SEARCH_ENABLED}
          hasClip={clip !== null}
          intro={intro}
          onToggleRecording={actions.onToggleRecording}
        />
      </m.div>

      <m.div className="landing__controls" variants={rise}>
        <Controls
          recording={recorder.recording}
          seconds={recorder.seconds}
          micError={recorder.error}
          clip={clip}
          searching={searching}
          paused={!SEARCH_ENABLED}
          failure={failure}
          groove={actions.groove}
          onGrooveChange={actions.onGrooveChange}
          onFile={actions.onFile}
          onClearClip={actions.onClearClip}
          onSearch={actions.onSearch}
        />
      </m.div>

      <m.a className="landing__cue" href="#about" variants={rise}>
        About this project <span aria-hidden="true">↓</span>
      </m.a>
    </m.section>
  );
}
