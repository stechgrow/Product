import type { ReactNode } from 'react';
export const chartTitles = ['Total Sales by Product', 'Total Sales by Product - Yearwise', 'Total Sales for Discounted Brands', 'Total Sales by Country', 'Total Sales by Country - Yearwise', 'Total Sales by Segment'];
export const chartContents = [
  { label: 'Total sales by product', title: chartTitles[0] },
  { label: 'Total sales by country', title: chartTitles[3] },
  { label: 'Total sales by product (Year)', title: chartTitles[1] },
  { label: 'Total sales by country (Year)', title: chartTitles[4] },
  { label: 'Total sales by discounted brand', title: chartTitles[2] },
  { label: 'Total sales by segment', title: chartTitles[5] },
];
export function chartId(title: string) { return `chart-${chartTitles.indexOf(title)}`; }
export default function BusinessSummary({ charts = {}, query = '' }: { charts?: Record<string, ReactNode>; query?: string }) {
  const visible = chartTitles.filter(title => title.toLowerCase().includes(query.toLowerCase()));
  return <section aria-label="Business summary" className="chart-grid">
    {visible.map(title => <article key={title} id={chartId(title)} tabIndex={-1} className="chart-panel"><h2>{title}</h2>{charts[title] ?? <div className="chart-placeholder" aria-hidden="true" />}</article>)}
  </section>;
}
