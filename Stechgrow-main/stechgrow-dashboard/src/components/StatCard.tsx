import type { HTMLAttributes, ReactNode } from 'react';

export interface StatCardProps extends HTMLAttributes<HTMLDivElement> {
  label: string;
  count: number | string;
  icon: ReactNode;
  className?: string;
}

export default function StatCard({
  label,
  count,
  icon,
  className = '',
  ...props
}: StatCardProps) {
  return (
    <div
      className={`stat-card w-full min-h-[76px] bg-[#1E1E1E] rounded-[10px] px-3 py-2.5 flex items-center justify-between gap-2 min-w-0 select-none border border-white/5 shadow-md transition-all duration-200 hover:border-white/10 hover:bg-[#232323] group ${className}`}
      data-metric={label}
      {...props}
    >
      <div className="stat-label-group flex items-center gap-2 min-w-0">
        <div className="stat-icon w-9 h-9 bg-[#111111] rounded-[10px] flex items-center justify-center shrink-0 transition-transform duration-200 group-hover:scale-105">
          {icon}
        </div>
        <span className="stat-label font-medium text-xs text-white break-words">
          {label}
        </span>
      </div>

      <span className="stat-value text-xl xl:text-2xl text-white whitespace-nowrap tabular-nums">
        {count}
      </span>
    </div>
  );
}
