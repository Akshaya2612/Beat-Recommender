import { useCallback, useReducer, useRef } from 'react';
import { describeSearchError, type SearchFailure } from '../lib/errors';
import { readStashedResult } from '../lib/session';
import { searchSimilar } from '../lib/searchClient';
import type { Clip, SearchResult } from '../types';

type SearchState =
  | { status: 'idle' }
  | { status: 'searching' }
  | { status: 'success'; result: SearchResult }
  | { status: 'error'; failure: SearchFailure };

type Action =
  | { type: 'start' }
  | { type: 'success'; result: SearchResult }
  | { type: 'failure'; failure: SearchFailure }
  | { type: 'reset' };

function reducer(_state: SearchState, action: Action): SearchState {
  switch (action.type) {
    case 'start':
      return { status: 'searching' };
    case 'success':
      return { status: 'success', result: action.result };
    case 'failure':
      return { status: 'error', failure: action.failure };
    case 'reset':
      return { status: 'idle' };
  }
}

function init(): SearchState {
  const result = readStashedResult();
  return result ? { status: 'success', result } : { status: 'idle' };
}

export function useSearch() {
  const [state, dispatch] = useReducer(reducer, undefined, init);
  const requestId = useRef(0);

  const run = useCallback(async (clip: Clip, grooveWeight: number) => {
    const id = ++requestId.current;
    dispatch({ type: 'start' });
    try {
      const result = await searchSimilar(clip, grooveWeight);
      if (id === requestId.current) dispatch({ type: 'success', result });
    } catch (error) {
      if (id === requestId.current)
        dispatch({ type: 'failure', failure: describeSearchError(error) });
    }
  }, []);

  const reset = useCallback(() => {
    requestId.current++; // a late answer from the old request must not come back
    dispatch({ type: 'reset' });
  }, []);

  return { state, run, reset };
}
