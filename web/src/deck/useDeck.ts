import { useCallback, useEffect, useReducer } from 'react';

const WHEEL_LOCK_MS = 800;
const SWIPE_PX = 50;

interface State {
  index: number;
  /** How many times each slide has been shown; charts remount on every visit to replay. */
  visits: number[];
}

type Action = { to: number } | { by: number };

/** Slide state, plus keyboard, wheel and swipe navigation. */
export function useDeck(count: number, onExit: () => void) {
  const [state, dispatch] = useReducer(
    (s: State, action: Action): State => {
      const target = 'to' in action ? action.to : s.index + action.by;
      const index = Math.min(Math.max(target, 0), count - 1);
      if (index === s.index) return s;
      const visits = [...s.visits];
      visits[index] = (visits[index] ?? 0) + 1;
      return { index, visits };
    },
    undefined,
    (): State => ({ index: 0, visits: Array.from({ length: count }, (_, i) => (i === 0 ? 1 : 0)) }),
  );

  const goTo = useCallback((to: number) => {
    dispatch({ to });
  }, []);
  const next = useCallback(() => {
    dispatch({ by: 1 });
  }, []);
  const prev = useCallback(() => {
    dispatch({ by: -1 });
  }, []);

  const { index } = state;

  useEffect(() => {
    let lockedUntil = 0;
    let touchY = 0;

    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const target = e.target as HTMLElement | null;
      if (target?.closest('input, textarea, select')) return;
      // Enter and Space also activate a focused button or link: leave those to the browser.
      const activates = e.key === 'Enter' || e.key === ' ';
      if (activates && target?.closest('button, a')) return;

      const forward =
        ['ArrowDown', 'ArrowRight', 'PageDown'].includes(e.key) || (activates && !e.shiftKey);
      const backward =
        ['ArrowUp', 'ArrowLeft', 'PageUp'].includes(e.key) || (activates && e.shiftKey);
      if (forward) next();
      else if (backward) prev();
      else if (e.key === 'Home') goTo(0);
      else if (e.key === 'End') goTo(count - 1);
      else if (e.key === 'Escape') onExit();
      else if (e.key === 'f' || e.key === 'F') {
        if (document.fullscreenElement) void document.exitFullscreen();
        else void document.documentElement.requestFullscreen();
      } else return;
      e.preventDefault();
    };

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const now = performance.now();
      if (Math.abs(e.deltaY) < 12 || now < lockedUntil) return;
      lockedUntil = now + WHEEL_LOCK_MS; // one slide per gesture, even on a free-spinning trackpad
      dispatch({ by: e.deltaY > 0 ? 1 : -1 });
    };

    const onTouchStart = (e: TouchEvent) => {
      touchY = e.touches[0]?.clientY ?? 0;
    };
    const onTouchEnd = (e: TouchEvent) => {
      const dy = touchY - (e.changedTouches[0]?.clientY ?? touchY);
      if (Math.abs(dy) > SWIPE_PX) dispatch({ by: dy > 0 ? 1 : -1 });
    };

    window.addEventListener('keydown', onKey);
    window.addEventListener('wheel', onWheel, { passive: false });
    window.addEventListener('touchstart', onTouchStart, { passive: true });
    window.addEventListener('touchend', onTouchEnd, { passive: true });
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('wheel', onWheel);
      window.removeEventListener('touchstart', onTouchStart);
      window.removeEventListener('touchend', onTouchEnd);
    };
  }, [count, goTo, next, onExit, prev]);

  return { index, visits: state.visits, goTo, next, prev };
}
