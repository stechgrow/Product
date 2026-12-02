import Card from './Card';
import SearchInput from './SearchInput';

export interface SidebarTopCardProps {
  isCollapsed?: boolean;
  onToggle?: () => void;
  className?: string;
  searchValue?: string;
  onSearchChange?: (value: string) => void;
}

export default function SidebarTopCard({
  isCollapsed = false,
  onToggle,
  className = '', searchValue, onSearchChange,
}: SidebarTopCardProps) {
  return (
    <Card
      className={`${
        isCollapsed
          ? 'w-[60px] py-3 px-2 flex flex-col items-center justify-between'
          : 'w-[220px] p-3 flex flex-col justify-between'
      } sidebar-top min-h-[116px] select-none shrink-0 transition-all duration-300 ${className}`}
    >
      <div
        className={`flex items-center ${
          isCollapsed ? 'flex-col gap-4 w-full' : 'justify-between w-full'
        }`}
      >
        <div className="brand-lockup flex items-center gap-3">
          <div className="brand-icon w-11 h-11 shrink-0" title="Stechgrow">
            <svg width="44" height="44" viewBox="0 0 44 44" fill="none">
              <rect width="44" height="44" rx="9" fill="url(#stechgrow-brand-grad)" />
              <path
                d="M30.85 9.63c.09 0 .14.1.09.18L27.9 14.43a.08.08 0 0 1-.07.05H17.35a.08.08 0 0 0-.08.08v4.41c0 .04.02.08.05.1l2.62 1.68c.07.04.17-.01.17-.1l.01-3.24c0-.07.05-.12.12-.12h11.15c.07 0 .12.05.12.12l-.03 11.08c0 .04-.02.08-.06.1l-3.27 1.8-6.07 3.78a.04.04 0 0 1-.03 0l-6.33-3.79-3.25-1.81a.08.08 0 0 1-.04-.07v-5.32c0-.09.09-.14.16-.1l8.63 4.98a.1.1 0 0 0 .11 0l4.58-2.64a.07.07 0 0 1 .07 0l1.08 1.08c.07.07.19.02.19-.08v-3.87c0-.07-.05-.12-.11-.12h-3.88c-.1 0-.15.12-.08.19l1.05 1.05a.1.1 0 0 1 0 .13l-2.94 1.7a.1.1 0 0 1-.11 0l-8.74-5.04a.08.08 0 0 1-.04-.07v-5.93c0-.02.01-.04.02-.06l3.15-4.77a.08.08 0 0 1 .07-.04h15.2Z"
                fill="white"
              />
              <defs>
                <linearGradient id="stechgrow-brand-grad" x1="5.5" y1="4.5" x2="39.5" y2="44" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#6200FF" />
                  <stop offset="1" stopColor="#3B0099" />
                </linearGradient>
              </defs>
            </svg>
          </div>

          {!isCollapsed && (
            <span className="text-white text-[16px] font-medium leading-none">
              Stechgrow
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={onToggle}
          aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className={`${
            isCollapsed
              ? 'w-9 h-9 rounded-lg bg-[#2C2C2C] text-white hover:bg-[#383838]'
              : 'w-7 h-7 text-zinc-400 hover:text-white'
          } sidebar-toggle flex items-center justify-center transition-all cursor-pointer hover:scale-105 active:scale-95 shrink-0`}
        >
          <svg
            width="24"
            height="24"
            viewBox="0 0 28 28"
            fill="none"
            className={`transition-transform duration-300 ${isCollapsed ? 'rotate-180' : ''}`}
          >
            <path d="M13.5231 23.6653V3.38086M13.5231 11.2692H23.6653M6.08545 3.38086H20.9607C21.678 3.38086 22.3659 3.66581 22.8731 4.17302C23.3803 4.68022 23.6653 5.36815 23.6653 6.08545V20.9607C23.6653 21.678 23.3803 22.3659 22.8731 22.8731C22.3659 23.3803 21.678 23.6653 20.9607 23.6653H6.08545C5.36815 23.6653 4.68022 23.3803 4.17302 22.8731C3.66581 22.3659 3.38086 21.678 3.38086 20.9607V6.08545C3.38086 5.73028 3.45082 5.37858 3.58673 5.05045C3.72265 4.72231 3.92187 4.42416 4.17302 4.17302C4.68022 3.66581 5.36815 3.38086 6.08545 3.38086Z" strokeWidth="1.5" strokeMiterlimit="10" strokeLinecap="round" strokeLinejoin="round" stroke="white"/>
          </svg>
        </button>
      </div>

      {!isCollapsed ? (
        <SearchInput value={searchValue} onChange={e => onSearchChange?.(e.target.value)} />
      ) : (
        <button
          type="button"
          onClick={onToggle}
          aria-label="AI Quick Search"
          className="w-9 h-9 rounded-lg bg-[#2C2C2C] flex items-center justify-center text-zinc-400 hover:text-white hover:bg-[#383838] transition-all cursor-pointer"
        >
          <svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor">
            <path
              d="M0.93 7.79a6.86 6.86 0 1 1 13.72 0 6.86 6.86 0 0 1-13.72 0Zm6.86-5.75a5.75 5.75 0 1 0 0 11.49 5.75 5.75 0 0 0 0-11.49Z"
              fillRule="evenodd"
              clipRule="evenodd"
            />
            <path d="M14.7 16.29c-.42-.05-.81-.29-1.05-.68l-.81-1.35c-.24-.41-.18-.93.16-1.26.21-.22.51-.32.8-.3.16.01.31.06.45.14l1.35.81c.8.48.93 1.58.28 2.23-.29.28-.65.42-1.02.42-.06 0-.11 0-.16-.01Z" />
          </svg>
        </button>
      )}
    </Card>
  );
}
