import { useState } from 'react';
import { MAP_GENRES, MAP_POINTS } from './mapPoints';

const COLORS = [
  '#02b8cc', // latin
  '#f59e0b', // hip-hop
  '#34d399', // pop
  '#f87171', // rock
  '#a78bfa', // asian pop
  '#d6a77a', // south asian
  '#f472b6', // electronic
  '#94a3b8', // r&b/soul
  '#facc15', // metal
  '#60a5fa', // ambient/classical
];

const W = 1000;
const H = 745;

/** The catalog map as SVG: hover or focus a genre in the legend to light up its region. */
export function CatalogMap() {
  const [hot, setHot] = useState<number | null>(null);
  return (
    <div className="cmap">
      <svg
        className="cmap__svg"
        viewBox={`0 0 ${String(W)} ${String(H)}`}
        role="img"
        aria-label="t-SNE map of a sample of the catalog: hip-hop, Latin, South Asian, ambient and classical, and metal form their own regions although genre was never used to place them"
      >
        {MAP_POINTS.map((pts, g) => (
          <g
            key={MAP_GENRES[g]}
            fill={COLORS[g]}
            className="cmap__genre"
            data-dim={hot !== null && hot !== g}
            style={{ '--d': `${String(g * 70)}ms` } as React.CSSProperties}
          >
            {pts.map(([x, y], i) => (
              <circle key={i} cx={x * W} cy={y * H} r={5.2} />
            ))}
          </g>
        ))}
      </svg>
      <ul className="cmap__legend">
        {MAP_GENRES.map((name, g) => (
          <li key={name}>
            <button
              type="button"
              className="cmap__chip"
              data-on={hot === g}
              onMouseEnter={() => {
                setHot(g);
              }}
              onMouseLeave={() => {
                setHot(null);
              }}
              onFocus={() => {
                setHot(g);
              }}
              onBlur={() => {
                setHot(null);
              }}
            >
              <span className="cmap__dot" style={{ background: COLORS[g] }} />
              {name}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
