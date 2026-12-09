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
import { GemsSlide } from './Gems';
import { HeardSlide } from './Heard';
import { MertSlide } from './Mert';
import { MethodsSlide } from './Methods';
import { ModelSlide } from './Model';
import { ObstaclesSlide } from './Obstacles';
import { PopulationSlide } from './Population';
import { PopularitySlide } from './Popularity';
import { QuestionsSlide } from './Questions';
import { ResultsSlide } from './Results';
import { TitleSlide } from './Title';
import { TryQrSlide } from './TryQr';

/**
 * The talk: Santi's opening (goal, data, Azure, copyright, crawl), the merged exploratory analysis,
 * then Akshaya's collection, model and results slides. Rights and credits live on /use-of-this-project.
 * Slides left out of the talk stay in this folder as files.
 */
export const SLIDES: { id: string; title: string; Slide: ComponentType }[] = [
  { id: 'title', title: 'Beat Recommender', Slide: TitleSlide },
  { id: 'questions', title: 'Two questions', Slide: QuestionsSlide },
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
  { id: 'architecture', title: 'Collecting our own data', Slide: ArchitectureSlide },
  { id: 'mert', title: 'Turning sound into numbers', Slide: MertSlide },
  { id: 'model', title: 'How it hears', Slide: ModelSlide },
  { id: 'results', title: 'The shortcut', Slide: ResultsSlide },
  { id: 'fix', title: 'The fix', Slide: FixSlide },
  { id: 'population', title: 'Heard alike? All songs', Slide: PopulationSlide },
  { id: 'heard', title: 'Heard alike? Our catalog', Slide: HeardSlide },
  { id: 'ear', title: 'Is it just our ear?', Slide: GemsSlide },
  { id: 'methods', title: 'Methods', Slide: MethodsSlide },
  { id: 'obstacles', title: 'Obstacles and limits', Slide: ObstaclesSlide },
  { id: 'conclusions', title: 'Conclusions', Slide: ConclusionsSlide },
  { id: 'try', title: 'Try it', Slide: TryQrSlide },
];
