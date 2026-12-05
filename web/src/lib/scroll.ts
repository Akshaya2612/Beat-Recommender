const HEADER_OFFSET = 56;

const easeInOutCubic = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

/**
 * Scrolls to an element with a slow ease in and out. The browser's built-in smooth scroll is
 * short and linear-feeling; this one takes ~0.9 s and stops as soon as the user scrolls.
 */
export function scrollToId(id: string, duration = 900): void {
  const target = document.getElementById(id);
  if (!target) return;
  // Never aim past the bottom of the page, or the scroll would stop abruptly at full speed.
  const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
  const to = Math.min(
    target.getBoundingClientRect().top + window.scrollY - HEADER_OFFSET,
    maxScroll,
  );

  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    window.scrollTo({ top: to, behavior: 'instant' });
    return;
  }

  const from = window.scrollY;
  const startedAt = performance.now();
  let frame = 0;
  const stop = () => {
    cancelAnimationFrame(frame);
    window.removeEventListener('wheel', stop);
    window.removeEventListener('touchstart', stop);
  };
  const step = (now: number) => {
    const progress = Math.min(1, (now - startedAt) / duration);
    window.scrollTo({ top: from + (to - from) * easeInOutCubic(progress), behavior: 'instant' });
    if (progress < 1) frame = requestAnimationFrame(step);
    else stop();
  };
  window.addEventListener('wheel', stop, { passive: true });
  window.addEventListener('touchstart', stop, { passive: true });
  frame = requestAnimationFrame(step);
}
