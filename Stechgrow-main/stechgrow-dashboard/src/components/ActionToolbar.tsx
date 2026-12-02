import { useEffect, useRef, useState } from 'react';
import type { ButtonHTMLAttributes } from 'react';
import { chartContents } from './BusinessSummary';

export type DashboardPeriod = 'week' | 'month' | 'year';
const periods: { value: DashboardPeriod; label: string }[] = [
  { value: 'week', label: 'Last week data' },
  { value: 'month', label: 'Last month data' },
  { value: 'year', label: 'Last year data' },
];
import InfoButton from './InfoButton';

export interface ActionToolbarProps {
  className?: string;
  period: DashboardPeriod | null;
  onPeriodChange: (period: DashboardPeriod) => void;
  onChartSelect: (title: string) => void;
  onRefreshClick?: () => void;
  onInfoClick?: () => void;
}

const btnClass =
  'w-10 h-10 bg-[#1E1E1E] rounded-[10px] flex items-center justify-center shrink-0 text-white transition-all hover:bg-[#2A2A2A] active:scale-95 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#6200FF]';

function SlidersButton({
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label="Filter"
      className={`${btnClass} ${className}`}
      {...props}
    >
      <svg
        width="24"
        height="24"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        className="shrink-0"
      >
        <path d="M3 7H12M18 7H21" />
        <circle cx="15" cy="7" r="3" />
        <path d="M3 17H6M12 17H21" />
        <circle cx="9" cy="17" r="3" />
      </svg>
    </button>
  );
}

function SortButton({
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label="Table contents"
      className={`${btnClass} ${className}`}
      {...props}
    >
      <svg
        width="24"
        height="24"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        className="shrink-0"
      >
        <path opacity="0.45" d="M20 6H14" />
        <path opacity="0.45" d="M20 12H4" />
        <path d="M20 18H10" />
      </svg>
    </button>
  );
}

function RefreshButton({
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      aria-label="Refresh"
      className={`${btnClass} ${className}`}
      {...props}
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 20 20"
        fill="currentColor"
        className="shrink-0"
      >
        <path d="M1.28 0h6.42v6.42H6.42V1.93C3.4 3.17 1.28 6.15 1.28 9.63c0 4.6 3.74 8.35 8.35 8.35a8.35 8.35 0 0 0 5.9-14.25v-1.32A9.63 9.63 0 1 1 0 9.63C0 6.06 1.93 2.95 4.8 1.28H1.28V0Z" />
      </svg>
    </button>
  );
}

export default function ActionToolbar({
  className = '', period, onPeriodChange, onChartSelect,
  onRefreshClick, onInfoClick,
}: ActionToolbarProps) {
  const [open, setOpen] = useState<'filter' | 'contents' | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const filterTrigger = useRef<HTMLDivElement>(null);
  const contentsTrigger = useRef<HTMLDivElement>(null);
  function closeAndFocus(which: 'filter' | 'contents') {
    setOpen(null);
    (which === 'filter' ? filterTrigger : contentsTrigger).current?.querySelector('button')?.focus();
  }
  useEffect(() => {
    if (!open) return;
    function outside(event: PointerEvent) {
      if (!root.current?.contains(event.target as Node)) setOpen(null);
    }
    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(null);
        (open === 'filter' ? filterTrigger : contentsTrigger).current?.querySelector('button')?.focus();
      }
    }
    document.addEventListener('pointerdown', outside);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('pointerdown', outside);
      document.removeEventListener('keydown', escape);
    };
  }, [open]);
  return (
    <div ref={root} className={`action-toolbar flex items-center gap-2 ${className}`}>
      <div ref={filterTrigger} className="toolbar-dropdown-anchor">
        <SlidersButton aria-label="Filter" aria-expanded={open === 'filter'} aria-controls={open === 'filter' ? 'date-filter-panel' : undefined} onClick={() => setOpen(v => v === 'filter' ? null : 'filter')} />
        {open === 'filter' && <div id="date-filter-panel" className="toolbar-dropdown date-dropdown" role="group" aria-label="Show dashboard by">
          <h2>Show dashboard by</h2>
          {periods.map(item => <button key={item.value} type="button" aria-pressed={period === item.value} onClick={() => { onPeriodChange(item.value); closeAndFocus('filter'); }}>{item.label}{period === item.value && <span className="period-check" aria-hidden="true">✓</span>}</button>)}
        </div>}
      </div>
      <div ref={contentsTrigger} className="toolbar-dropdown-anchor">
        <SortButton aria-expanded={open === 'contents'} aria-controls={open === 'contents' ? 'table-contents-panel' : undefined} onClick={() => setOpen(v => v === 'contents' ? null : 'contents')} />
        {open === 'contents' && <div id="table-contents-panel" className="toolbar-dropdown contents-dropdown" role="group" aria-label="Table contents">
          <h2>Table contents</h2>
          {chartContents.map(item => <button key={item.title} type="button" onClick={() => { setOpen(null); onChartSelect(item.title); }}>{item.label}</button>)}
        </div>}
      </div>
      <RefreshButton onClick={() => { setOpen(null); onRefreshClick?.(); }} />
      <InfoButton onInfoClick={() => { setOpen(null); onInfoClick?.(); }} />
    </div>
  );
}
