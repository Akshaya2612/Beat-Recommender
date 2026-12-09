import { useId } from 'react';

interface YearLineProps {
  /** One value per year, starting at `start`. */
  values: number[];
  start: number;
  ratio: number;
  color: string;
  format?: (v: number) => string;
  /** Years where one crawl batch ends and the next begins (drawn as dotted lines). */
  marks?: number[];
}

const W = 300;
const PAD = { top: 12, right: 30, bottom: 20, left: 34 };

/** A "nice" step so the axis shows round numbers. */
function ticks(lo: number, hi: number, n = 4) {
  const raw = (hi - lo) / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find((m) => m * mag >= raw) ?? 10) * mag;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(v);
  return out;
}

/** A line over years with a real y axis, zoomed to the data so the trend is visible. */
export function YearLine({ values, start, ratio, color, format, marks = [] }: YearLineProps) {
  const id = useId();
  const H = W / ratio;
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  const span = hi - lo || 1;
  const yTicks = ticks(lo - span * 0.08, hi + span * 0.08);
  const yMin = Math.min(lo - span * 0.08, yTicks[0] ?? lo);
  const yMax = Math.max(hi + span * 0.08, yTicks[yTicks.length - 1] ?? hi);
  const end = start + values.length - 1;
  const x = (year: number) =>
    PAD.left + ((year - start) / (end - start)) * (W - PAD.left - PAD.right);
  const y = (v: number) => PAD.top + (1 - (v - yMin) / (yMax - yMin)) * (H - PAD.top - PAD.bottom);
  const fmt = format ?? ((v: number) => String(Math.round(v * 100) / 100));
  const line = values
    .map((v, i) => `${i ? 'L' : 'M'}${x(start + i).toFixed(1)} ${y(v).toFixed(1)}`)
    .join(' ');
  const area = `${line} L${x(end).toFixed(1)} ${String(H - PAD.bottom)} L${x(start).toFixed(1)} ${String(H - PAD.bottom)} Z`;
  const last = values[values.length - 1] ?? 0;
  const xTicks = [1980, 1990, 2000, 2010, 2020].filter((t) => t >= start && t <= end);

  return (
    <svg className="yline" viewBox={`0 0 ${String(W)} ${H.toFixed(1)}`} aria-hidden="true">
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={color} stopOpacity="0.28" />
          <stop offset="1" stopColor={color} stopOpacity="0" />
        </linearGradient>
      </defs>
      {yTicks.map((t) => (
        <g key={t}>
          <line className="yline__grid" x1={PAD.left} x2={W - PAD.right} y1={y(t)} y2={y(t)} />
          <text className="yline__tick" x={PAD.left - 6} y={y(t) + 3} textAnchor="end">
            {fmt(t)}
          </text>
        </g>
      ))}
      {marks.map((m) => (
        <line
          key={m}
          className="yline__mark"
          x1={x(m)}
          x2={x(m)}
          y1={PAD.top}
          y2={H - PAD.bottom}
        />
      ))}
      {xTicks.map((t) => (
        <text key={t} className="yline__tick" x={x(t)} y={H - 5} textAnchor="middle">
          {t}
        </text>
      ))}
      <path className="yline__area" d={area} fill={`url(#${id})`} />
      <path className="yline__line" d={line} stroke={color} pathLength={100} />
      <circle className="yline__dot" cx={x(end)} cy={y(last)} r="3.2" fill={color} />
      <text className="yline__end" x={x(end) + 6} y={y(last) + 3.5} fill={color}>
        {fmt(last)}
      </text>
    </svg>
  );
}
