import { Area } from '@/components/charts/area';
import { AreaChart } from '@/components/charts/area-chart';
import { Bar } from '@/components/charts/bar';
import { BarChart } from '@/components/charts/bar-chart';
import { BarXAxis } from '@/components/charts/bar-x-axis';
import { BarYAxis } from '@/components/charts/bar-y-axis';
import { Grid } from '@/components/charts/grid';
import { ChartTooltip } from '@/components/charts/tooltip';
import { XAxis } from '@/components/charts/x-axis';

type Row = Record<string, unknown>;

interface Series {
  key: string;
  color: string;
}

interface BarsProps {
  data: Row[];
  /** Key of the category (label) in each row. */
  x: string;
  series: Series[];
  ratio: number;
  horizontal?: boolean;
  /** Print the value inside each bar when it fits. */
  showValue?: boolean;
  formatValue?: (value: number) => string;
}

/** Bars from a list of rows: vertical or horizontal, one or several series side by side. */
export function Bars({
  data,
  x,
  series,
  ratio,
  horizontal = false,
  showValue = false,
  formatValue,
}: BarsProps) {
  // Room for the longest category label of a horizontal chart (about 6.6px per character).
  const labelSpace = Math.ceil(Math.max(...data.map((d) => String(d[x]).length)) * 6.6) + 22;
  return (
    <BarChart
      data={data}
      xDataKey={x}
      aspectRatio={`${ratio} / 1`}
      orientation={horizontal ? 'horizontal' : 'vertical'}
      margin={
        horizontal
          ? { top: 8, right: 16, bottom: 26, left: labelSpace }
          : { top: 12, right: 8, bottom: 28, left: 8 }
      }
      barGap={0.28}
    >
      <Grid horizontal={!horizontal} vertical={horizontal} numTicksRows={4} numTicksColumns={4} />
      {series.map((s) => (
        <Bar
          key={s.key}
          dataKey={s.key}
          fill={s.color}
          lineCap={4}
          showValue={showValue}
          valueLabelColor="#08090a"
          valueLabelFormatter={formatValue}
        />
      ))}
      {horizontal ? <BarYAxis /> : null}
      <BarXAxis />
      <ChartTooltip />
    </BarChart>
  );
}

/** One series over calendar years. */
export function YearArea({
  data,
  dataKey,
  ratio,
  color,
}: {
  data: Row[];
  dataKey: string;
  ratio: number;
  color: string;
}) {
  return (
    <AreaChart
      data={data}
      xDataKey="date"
      aspectRatio={`${ratio} / 1`}
      margin={{ top: 12, right: 24, bottom: 28, left: 24 }}
    >
      <Grid horizontal numTicksRows={4} />
      <Area dataKey={dataKey} fill={color} stroke={color} />
      <XAxis numTicks={6} />
      <ChartTooltip />
    </AreaChart>
  );
}
