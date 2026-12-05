import type * as GradioNamespace from '@gradio/client';
import { SPACE_ID } from '../config';
import type { Clip, SearchResult } from '../types';
import { parseResults } from './parseResults';

type GradioModule = typeof GradioNamespace;
type GradioClient = Awaited<ReturnType<GradioModule['Client']['connect']>>;

let connection: Promise<{ gradio: GradioModule; client: GradioClient }> | null = null;

/** Loads the Gradio client on demand so it stays out of the first page load. */
function connect() {
  connection ??= import('@gradio/client').then(async (gradio) => ({
    gradio,
    client: await gradio.Client.connect(SPACE_ID),
  }));
  // A failed connection must not be cached, or every retry would fail the same way.
  connection.catch(() => {
    connection = null;
  });
  return connection;
}

/** Wakes the Space and loads the client while the user is still picking a clip. */
export function warmUp(): void {
  connect().catch(() => undefined);
}

function extensionFor(type: string): string {
  if (type.includes('webm')) return 'webm';
  if (type.includes('mp4') || type.includes('aac')) return 'm4a';
  if (type.includes('ogg')) return 'ogg';
  return 'audio';
}

export async function searchSimilar(clip: Clip, grooveWeight: number): Promise<SearchResult> {
  const { gradio, client } = await connect();
  const file =
    clip.blob instanceof File
      ? clip.blob
      : new File([clip.blob], `clip.${extensionFor(clip.blob.type)}`, { type: clip.blob.type });

  const response = await client.predict('/search', {
    audio_path: gradio.handle_file(file),
    groove_weight: grooveWeight,
  });
  const [html] = response.data as unknown[];
  if (typeof html !== 'string') throw new Error('Unexpected response from the model.');
  return parseResults(html);
}
