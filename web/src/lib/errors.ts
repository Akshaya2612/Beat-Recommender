import { NoResultsError } from './parseResults';

/** Thrown instead of touching the network while search is switched off. */
export class SearchDisabledError extends Error {
  constructor() {
    super('Search is switched off.');
  }
}

export interface SearchFailure {
  title: string;
  detail: string;
}

/** Hugging Face phrases it as "You have exceeded your ZeroGPU runs limit ...". */
const QUOTA = /zerogpu|gpu quota|runs limit|exceeded your/i;

function messageOf(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === 'string') return error;
  if (typeof error === 'object' && error !== null && 'message' in error) {
    const { message } = error;
    if (typeof message === 'string') return message;
  }
  return '';
}

/** Turns whatever the search threw into text a visitor can act on. */
export function describeSearchError(error: unknown): SearchFailure {
  const message = messageOf(error);
  if (QUOTA.test(message)) {
    return {
      title: 'Daily limit reached',
      detail:
        'This demo runs on a shared free GPU, and your allowance for today is used up. ' +
        'It resets about 24 hours after your first search, so please try again tomorrow.',
    };
  }
  if (error instanceof SearchDisabledError) {
    return {
      title: 'Search is paused',
      detail: 'The matching demo is switched off for now. Please check back soon.',
    };
  }
  if (error instanceof NoResultsError) return { title: 'Nothing to match', detail: message };
  return {
    title: 'The search failed',
    detail: message || 'Something went wrong. Please try again in a moment.',
  };
}
