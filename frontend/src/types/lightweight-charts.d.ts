declare module 'lightweight-charts' {
  export function createChart(container: HTMLElement, options?: any): any;
  export type UTCTimestamp = number;
  export type CandlestickData = { time: UTCTimestamp | string; open: number; high: number; low: number; close: number };
  export type IChartApi = any;
  export type LineData = { time: UTCTimestamp | string; value: number };
  export function isBusinessDay(arg: any): boolean;
  export const version: string;
}
