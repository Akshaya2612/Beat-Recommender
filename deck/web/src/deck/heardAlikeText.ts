import { heardAlike } from './stats';

/** Plain-words verdict of the direct test, so the titles follow whatever the notebook found. */
export function heardAlikeVerdict(): { title: string; finding: string | null } {
  const { pending, spearman } = heardAlike;
  if (pending) {
    return { title: 'The direct test: are songs that sound alike heard alike?', finding: null };
  }
  const gap = spearman.sound - spearman.shelf;
  const nums = `correlation ${spearman.sound.toFixed(2)} vs ${spearman.shelf.toFixed(2)} for the same genre and decade`;
  if (spearman.sound < 0.15) {
    return {
      title: 'Sounding like a hit doesn’t get you heard like one',
      finding: `${Math.round(heardAlike.hitsWith3BottomHalf * 100)}% of hits have 3+ of their 10 sound-alikes in the bottom half of their year (correlation ${spearman.sound.toFixed(2)}).`,
    };
  }
  if (gap < 0.1) {
    return {
      title:
        'Songs that sound alike are heard no more alike than any song of the same genre and era',
      finding: `Part 2: sounding alike adds little beyond genre and era (${nums}).`,
    };
  }
  return {
    title:
      'Songs that sound alike are heard somewhat alike, beyond genre and era, but far from equally',
    finding: `Part 2: sounding alike goes with being heard alike, partly (${nums}).`,
  };
}
