import type { ReactNode } from 'react';

/** Hand-drawn line icons for the architecture; every path draws itself when its slide is shown. */
const PATHS: Record<string, ReactNode> = {
  // Database cylinder
  database: (
    <>
      <ellipse cx="12" cy="5.5" rx="7" ry="2.8" />
      <path d="M5 5.5v13c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8v-13" />
      <path d="M5 12c0 1.6 3.1 2.8 7 2.8s7-1.2 7-2.8" />
    </>
  ),
  // Container: a box of cubes
  container: (
    <>
      <path d="M3 8l9-4.5L21 8v8l-9 4.5L3 16z" />
      <path d="M3 8l9 4.5L21 8M12 12.5v8" />
      <path className="ico__spin" d="M7.5 5.8l9 4.5" />
    </>
  ),
  // GPU chip
  chip: (
    <>
      <rect x="6" y="6" width="12" height="12" rx="2" />
      <rect className="ico__beat" x="9.5" y="9.5" width="5" height="5" rx="1" />
      <path d="M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3" />
    </>
  ),
  // Training: a small network
  network: (
    <>
      <circle cx="5" cy="6" r="2" />
      <circle cx="5" cy="18" r="2" />
      <circle cx="12" cy="12" r="2" />
      <circle cx="19" cy="7" r="2" />
      <circle cx="19" cy="17" r="2" />
      <path d="M6.8 7l3.4 3.9M6.8 17l3.4-3.9M13.9 11l3.4-3M13.9 13l3.4 3" />
    </>
  ),
  // App window with a waveform
  app: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2.5" />
      <path d="M3 9h18" />
      <path className="ico__wave" d="M7 15v1M10 13.5v4M13 12v7M16 14v3M19 15v1" />
    </>
  ),
  // Website: a globe
  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18" />
      <ellipse cx="12" cy="12" rx="4" ry="9" />
    </>
  ),
  // Blob storage: stacked layers
  stack: (
    <>
      <path d="M12 3l9 4.5-9 4.5-9-4.5z" />
      <path d="M3 12l9 4.5 9-4.5" />
      <path d="M3 16.5L12 21l9-4.5" />
    </>
  ),
  folder: <path d="M3 7a2 2 0 0 1 2-2h4l2 2.5h8a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />,
  share: (
    <>
      <rect x="3" y="4" width="18" height="16" rx="2.5" />
      <path d="M7 9h10M7 13h10M7 17h6" />
    </>
  ),
  // Two waves: "sounds like"
  waves: (
    <>
      <path d="M2 9c2-4 4-4 6 0s4 4 6 0 4-4 6 0" />
      <path d="M2 16c2-4 4-4 6 0s4 4 6 0 4-4 6 0" />
    </>
  ),
  trend: (
    <>
      <path d="M3 20h18" />
      <path d="M4 16l5-5 4 3 7-8" />
      <path d="M15 6h5v5" />
    </>
  ),
  lock: (
    <>
      <rect x="5" y="11" width="14" height="9" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
      <path d="M12 15v2" />
    </>
  ),
  code: (
    <>
      <path d="M8 7l-5 5 5 5" />
      <path d="M16 7l5 5-5 5" />
      <path d="M13.5 5l-3 14" />
    </>
  ),
  key: (
    <>
      <rect x="5" y="10" width="14" height="10" rx="2" />
      <path d="M8 10V7a4 4 0 0 1 8 0v3" />
    </>
  ),
};

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 28 }: { name: IconName; size?: number }) {
  return (
    <svg
      className={`ico ico--${name}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {PATHS[name]}
    </svg>
  );
}

/** The bare paths, for drawing an icon inside a larger SVG. */
export function IconPaths({ name }: { name: IconName }) {
  return <>{PATHS[name]}</>;
}
