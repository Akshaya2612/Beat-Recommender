import type { ComponentType } from 'react';
import { ArchitectureSlide } from './Architecture';
import { AugmentSlide } from './Augment';
import { AzureSlide } from './Azure';
import { CeilingSlide } from './Ceiling';
import { ClosingSlide, TrySlide } from './Closing';
import { ConclusionsSlide } from './Conclusions';
import { CrawlerSlide } from './Crawler';
import { DataSlide } from './Data';
import { EnrichSlide } from './Enrich';
import { ExploreSlide } from './Explore';
import { GoalSlide } from './Goal';
import { ModelSlide } from './Model';
import { ObstaclesSlide } from './Obstacles';
import { ProcessSlide } from './Process';
import { ResultsSlide } from './Results';
import { StructureSlide } from './Structure';
import { TitleSlide } from './Title';

export const SLIDES: { id: string; title: string; Slide: ComponentType }[] = [
  { id: 'title', title: 'Beat Recommender', Slide: TitleSlide },
  { id: 'process', title: 'The process', Slide: ProcessSlide },
  { id: 'goal', title: 'The goal', Slide: GoalSlide },
  { id: 'data', title: 'The data', Slide: DataSlide },
  { id: 'explore', title: 'Exploratory analysis', Slide: ExploreSlide },
  { id: 'structure', title: 'Structure', Slide: StructureSlide },
  { id: 'ceiling', title: 'What metadata can do', Slide: CeilingSlide },
  { id: 'augment', title: 'Augmenting the data', Slide: AugmentSlide },
  { id: 'crawler', title: 'The crawler', Slide: CrawlerSlide },
  { id: 'enrich', title: 'Lyrics and MIDI', Slide: EnrichSlide },
  { id: 'architecture', title: 'Architecture', Slide: ArchitectureSlide },
  { id: 'azure', title: 'Inside Azure', Slide: AzureSlide },
  { id: 'model', title: 'How the demo works', Slide: ModelSlide },
  { id: 'results', title: 'Results', Slide: ResultsSlide },
  { id: 'obstacles', title: 'Obstacles', Slide: ObstaclesSlide },
  { id: 'conclusions', title: 'Conclusions', Slide: ConclusionsSlide },
  { id: 'try', title: 'Try it', Slide: TrySlide },
  { id: 'closing', title: 'Use of this project', Slide: ClosingSlide },
];
