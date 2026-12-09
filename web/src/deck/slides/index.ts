import type { ComponentType } from 'react';
import { ArchitectureSlide } from './Architecture';
import { AugmentSlide } from './Augment';
import { AzureSlide } from './Azure';
import { CeilingSlide } from './Ceiling';
import { TrySlide } from './Closing';
import { ConclusionsSlide } from './Conclusions';
import { CopyrightSlide } from './Copyright';
import { CrawlSlide } from './Crawl';
import { CrawlerSlide } from './Crawler';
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
 * The talk (slides 1 to 22):
 * - Santiago: 1 to 3 (title, the two questions, Embeat) and 9 to 12 (what metadata can do, copyright,
 *   the ISRC bridge, and the live demo).
 * - The other teammates: 4 to 8, the exploratory analysis (popularity, years, genre, artists, words).
 * - Akshaya: 13 to 22, from Azure and the MERT map through the model, the hit analysis and the
 *   conclusions, ending on the QR code to the demo.
 * After the QR slide comes the appendix, for questions: augmenting the data, the crawl in numbers, the
 * pipeline, methods, and obstacles. Rights and credits live on /use-of-this-project.
 * Slides left out of the deck stay in this folder as files.
 */
export const SLIDES: { id: string; title: string; Slide: ComponentType }[] = [
  { id: 'title', title: 'Beat Recommender', Slide: TitleSlide },
  { id: 'questions', title: 'Two questions', Slide: QuestionsSlide },
  { id: 'data', title: 'Embeat', Slide: DataSlide },
  { id: 'popularity', title: 'Popularity', Slide: PopularitySlide },
  { id: 'eda-years', title: 'Songs through the years', Slide: EdaYearsSlide },
  { id: 'eda-genre', title: 'Genre and hits', Slide: EdaGenreSlide },
  { id: 'eda-artists', title: 'Who owns the hits', Slide: EdaArtistsSlide },
  { id: 'eda-words', title: 'Words in hits', Slide: EdaWordsSlide },
  { id: 'ceiling', title: 'What metadata can do', Slide: CeilingSlide },
  { id: 'copyright', title: 'Copyright and the crawl', Slide: CopyrightSlide },
  { id: 'crawler', title: 'ISRC as the bridge', Slide: CrawlerSlide },
  { id: 'demo', title: 'Hear it for yourself', Slide: TrySlide },
  { id: 'azure', title: 'Azure', Slide: AzureSlide },
  { id: 'mert', title: 'Turning sound into numbers', Slide: MertSlide },
  { id: 'model', title: 'How it hears', Slide: ModelSlide },
  { id: 'results', title: 'The shortcut', Slide: ResultsSlide },
  { id: 'fix', title: 'The fix', Slide: FixSlide },
  { id: 'population', title: 'Heard alike? All songs', Slide: PopulationSlide },
  { id: 'heard', title: 'Heard alike? Our catalog', Slide: HeardSlide },
  { id: 'ear', title: 'Is it just our ear?', Slide: GemsSlide },
  { id: 'conclusions', title: 'Conclusions', Slide: ConclusionsSlide },
  { id: 'try', title: 'Try it', Slide: TryQrSlide },
  // Appendix
  { id: 'augment', title: 'Appendix: augmenting the data', Slide: AugmentSlide },
  { id: 'crawl', title: 'Appendix: the crawl in numbers', Slide: CrawlSlide },
  { id: 'architecture', title: 'Appendix: collecting our own data', Slide: ArchitectureSlide },
  { id: 'methods', title: 'Appendix: methods', Slide: MethodsSlide },
  { id: 'obstacles', title: 'Appendix: obstacles and limits', Slide: ObstaclesSlide },
];
