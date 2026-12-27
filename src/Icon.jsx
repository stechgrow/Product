const P = {
  grid: <><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M10 3v18M10 12h11" /></>,
  chart: <><circle cx="12" cy="12" r="9" /><path d="M7 13l3-3 3 3 4-5" /></>,
  chart2: <><circle cx="12" cy="12" r="9" /><path d="M8 14l2.5-3 2.5 2 3-4" /></>,
  asterisk: <path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9" />,
  check: <><circle cx="12" cy="12" r="9.5" /><path d="M7.5 12.5l3 3 6-7" /></>,
  clipboard: <><rect x="5" y="4" width="14" height="17" rx="2" /><path d="M9 4V3h6v1M9 11h6M9 15h6" /></>,
  sliders: <><path d="M3 7h18M3 17h18" /><circle cx="9" cy="7" r="2.3" fill="#1e1e1e" /><circle cx="15" cy="17" r="2.3" fill="#1e1e1e" /></>,
  palette: <><path d="M12 3a9 9 0 100 18c1.4 0 2-1 1.5-2-.6-1.2.2-2.5 1.6-2.5H17a4 4 0 004-4c0-5-4-9.5-9-9.5z" /><circle cx="7.5" cy="11" r="1" /><circle cx="10" cy="7.5" r="1" /><circle cx="15" cy="7.5" r="1" /></>,
  headphone: <><path d="M4 14v-2a8 8 0 0116 0v2" /><rect x="3" y="14" width="4" height="6" rx="1.5" /><rect x="17" y="14" width="4" height="6" rx="1.5" /></>,
  gear: <><circle cx="12" cy="12" r="3" /><path d="M12 2.5l1.6 2.6 3-.6.6 3 2.7 1.5-1.4 2.7 1.4 2.7-2.7 1.5-.6 3-3-.6L12 21.5l-1.6-2.6-3 .6-.6-3-2.7-1.5 1.4-2.7-1.4-2.7 2.7-1.5.6-3 3 .6z" /></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5L21 21" /></>,
  upload: <><path d="M12 16V4M7 9l5-5 5 5" /><path d="M4 15v4a1 1 0 001 1h14a1 1 0 001-1v-4" /></>,
  bell: <><path d="M6 17V11a6 6 0 0112 0v6l1.5 2h-15z" /><path d="M10 21h4" /></>,
  refresh: <><path d="M20 12a8 8 0 11-2.6-5.9" /><path d="M20 4v5h-5" /></>,
  info: <><circle cx="12" cy="12" r="9.5" /><path d="M12 11v6M12 7.5v.5" /></>,
  menu: <path d="M4 7h16M8 12h12M12 17h8" />,
  filter: <><path d="M4 7h16M4 12h10M4 17h5" /><circle cx="18" cy="12" r="1.5" /></>,
  flag: <path d="M6 21V4M6 4h11l-2.5 4L17 12H6" fill="currentColor" />,
  arrow: <path d="M8 16L16 8M9 8h7v7" />,
  chat: <><path d="M4 5h16v11H9l-5 4z" /><path d="M9 9.5h.01M12 9.5h.01M15 9.5h.01" strokeWidth="2.4" /></>,
  panel: <><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M10 3v18" /></>,
  up: <path d="M12 20V5M6 11l6-6 6 6" />,
  down: <path d="M12 4v15M6 13l6 6 6-6" />,
}
export default function Icon({ name, size = 24, color = '#fff', stroke = 1.6, style }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={stroke}
      strokeLinecap="round" strokeLinejoin="round" style={{ display: 'block', color, ...style }}>
      {P[name]}
    </svg>
  )
}
