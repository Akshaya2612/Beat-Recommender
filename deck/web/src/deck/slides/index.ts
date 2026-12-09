import type { ComponentType } from 'react';
import { ArchitectureSlide } from './Architecture';
import { AugmentSlide } from './Augment';
import { AzureSlide } from './Azure';
import { CeilingSlide } from './Ceiling';
import { ConclusionsSlide } from './Conclusions';
import { CopyrightSlide } from './Copyright';
import { CrawlSlide } from './Crawl';
import { DataSlide } from './Data';
import { EdaArtistsSlide, EdaGenreSlide, EdaWordsSlide, EdaYearsSlide } from './Eda';
import { FixSlide } from './Fix';
import { HeardSlide } from './Heard';
import { HitSoundSlide } from './HitSound';
import { MertSlide } from './Mert';
import { MethodsSlide } from './Methods';
import { ModelSlide } from './Model';
import { ObstaclesSlide } from './Obstacles';
import { PopulationSlide } from './Population';
import { PopularitySlide } from './Popularity';
import { QuestionsSlide } from './Questions';
import { ResultsSlide } from './Results';
import { SoundAlikeSlide } from './SoundAlike';
import { TitleSlide } from './Title';
import { TrySlide } from './Closing';

/**
 * The talk, merged: Santi's opening, data and exploratory analysis set up the two questions; Akshaya's Part 1
 * (can we measure "sounds alike"?) and Part 2 (are songs that sound alike heard alike?) answer them.
 * Rights and credits live on /use-of-this-project. Backup slides come after Conclusions.
 * Slides left out of the talk stay in this folder as files.
 */
export const SLIDES: { id: string; title: string; Slide: ComponentType }[] = [
  { id: 'title', title: 'Beat Recommender', Slide: TitleSlide },
  { id: 'questions', title: 'Two questions', Slide: QuestionsSlide },
  // Setup: the data, how we added the audio, and what the data told us
  { id: 'data', title: 'Embeat', Slide: DataSlide },
  { id: 'augment', title: 'Augmenting the data', Slide: AugmentSlide },
  { id: 'azure', title: 'Azure', Slide: AzureSlide },
  { id: 'copyright', title: 'Copyright and the crawl', Slide: CopyrightSlide },
  { id: 'crawl', title: 'The crawl in numbers', Slide: CrawlSlide },
  { id: 'popularity', title: 'Popularity', Slide: PopularitySlide },
  { id: 'eda-years', title: 'Songs through the years', Slide: EdaYearsSlide },
  { id: 'eda-genre', title: 'Genre and hits', Slide: EdaGenreSlide },
  { id: 'eda-artists', title: 'Who owns the hits', Slide: EdaArtistsSlide },
  { id: 'eda-words', title: 'Words in hits', Slide: EdaWordsSlide },
  { id: 'ceiling', title: 'What metadata can do', Slide: CeilingSlide },
  // Part 1: can we measure "sounds alike"?
  { id: 'mert', title: 'Turning sound into numbers', Slide: MertSlide },
  { id: 'results', title: 'The shortcut', Slide: ResultsSlide },
  { id: 'fix', title: 'The fix', Slide: FixSlide },
  { id: 'methods', title: 'Methods', Slide: MethodsSlide },
  { id: 'model', title: 'How it hears', Slide: ModelSlide },
  { id: 'try', title: 'Live demo', Slide: TrySlide },
  // Part 2: are songs that sound alike heard alike?
  { id: 'soundalike', title: 'The direct test', Slide: SoundAlikeSlide },
  { id: 'hitsound', title: 'Is there a hit sound?', Slide: HitSoundSlide },
  { id: 'population', title: 'Heard alike? All songs', Slide: PopulationSlide },
  { id: 'heard', title: 'Heard alike? Our catalog', Slide: HeardSlide },
  { id: 'conclusions', title: 'Conclusions', Slide: ConclusionsSlide },
  // Backup, for questions
  { id: 'architecture', title: 'The full pipeline', Slide: ArchitectureSlide },
  { id: 'obstacles', title: 'Obstacles and limits', Slide: ObstaclesSlide },
];
