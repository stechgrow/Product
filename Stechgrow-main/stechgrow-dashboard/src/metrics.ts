export type Metrics = { sales: number; profit: number; units: number; countries: number };
// Figma reference values only, not real business data.
export const demoMetrics: Metrics = { sales: 119000000, profit: 15000000, units: 1000000, countries: 647 };
export function formatMetric(value: number): string {
  return new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 }).format(value).replace(/([\d])([KMBT])$/, '$1 $2');
}
export function parseMetrics(text: string): Metrics {
  const data: unknown = JSON.parse(text);
  if (!data || typeof data !== 'object') throw new Error('Expected a JSON object.');
  const result = {} as Metrics;
  for (const key of ['sales', 'profit', 'units', 'countries'] as const) {
    const value = (data as Record<string, unknown>)[key];
    if (typeof value !== 'number' || !Number.isFinite(value) || ((key === 'units' || key === 'countries') && (!Number.isInteger(value) || value < 0))) throw new Error(`Invalid ${key} value.`);
    result[key] = value;
  }
  return result;
}
