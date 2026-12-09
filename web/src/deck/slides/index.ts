import type { ComponentType } from 'react';
import { ArchitectureSlide } from './Architecture';
import { AugmentSlide } from './Augment';
import { CeilingSlide } from './Ceiling';
import { TrySlide } from './Closing';
import { ConclusionsSlide } from './Conclusions';
import { DataSlide } from './Data';
import { ExploreSlide } from './Explore';
import { FixSlide } from './Fix';
import { GoalSlide } from './Goal';
import { HeardSlide } from './Heard';
import { HookSlide } from './Hook';
import { MertSlide } from './Mert';
import { MethodsSlide } from './Methods';
import { ModelSlide } from './Model';
import { ObstaclesSlide } from './Obstacles';
import { PopulationSlide } from './Population';
import { ProcessSlide } from './Process';
import { ResultsSlide } from './Results';
import { TitleSlide } from './Title';

/**
 * "Sound alike, heard alike?" (about 15 minutes, 19 slides). Azure, Crawler, Enrich, Structure and Closing
 * are kept as files but left out of the talk; their key facts moved into Augment, Methods, Obstacles and the Conclusions footnote.
 */
export const SLIDES: { id: string; title: string; Slide: ComponentType }[] = [
  { id: 'title', title: 'Sound alike, heard alike?', Slide: TitleSlide },
  { id: 'hook', title: 'Why we asked', Slide: HookSlide },
  { id: 'goal', title: 'The question', Slide: GoalSlide },
  { id: 'process', title: 'The process', Slide: ProcessSlide },
  { id: 'data', title: 'The data', Slide: DataSlide },
  { id: 'explore', title: 'Exploratory analysis', Slide: ExploreSlide },
  { id: 'ceiling', title: 'What metadata can do', Slide: CeilingSlide },
  { id: 'augment', title: 'Our own dataset', Slide: AugmentSlide },
  { id: 'architecture', title: 'Collecting our own data', Slide: ArchitectureSlide },
  { id: 'mert', title: 'Turning sound into numbers', Slide: MertSlide },
  { id: 'model', title: 'How it hears', Slide: ModelSlide },
  { id: 'results', title: 'The shortcut', Slide: ResultsSlide },
  { id: 'fix', title: 'The fix', Slide: FixSlide },
  { id: 'population', title: 'Heard alike? All songs', Slide: PopulationSlide },
  { id: 'heard', title: 'Heard alike? Our catalog', Slide: HeardSlide },
  { id: 'try', title: 'Live demo', Slide: TrySlide },
  { id: 'methods', title: 'Methods', Slide: MethodsSlide },
  { id: 'obstacles', title: 'Obstacles and limits', Slide: ObstaclesSlide },
  { id: 'conclusions', title: 'Conclusions', Slide: ConclusionsSlide },
];
