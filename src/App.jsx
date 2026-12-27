import { useEffect, useRef, useState } from 'react'
import Icon from './Icon.jsx'
import {
  NAV_TOP, NAV_BOTTOM, KPI_CARDS, CHART_XS, CHART_SERIES, CHART_TABS, CHART_TAB_KEYS, CHART_TAB_W,
  CHART_TAB_X, VARIANTS, VARIANT_X, VARIANT_W, VARIANT_SCALE, DOT_INDEXES, STABILITY, TABLE_ROWS,
} from './data.js'

const BASE = 661
const smooth = (pts) => {
  let d = `M${pts[0][0]},${pts[0][1]}`
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6]
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6]
    d += ` C${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${p2[0]},${p2[1]}`
  }
  return d
}
const at = (l, t, w, h) => ({ left: l, top: t, width: w, height: h })

export default function App() {
  const [scale, setScale] = useState(1)
  const [offset, setOffset] = useState({ x: 0, y: 0 })
  const [activeNav, setActiveNav] = useState('risk')
  const [chartTab, setChartTab] = useState(0)
  const [variant, setVariant] = useState(0)
  const [hover, setHover] = useState(11)
  const [toggles, setToggles] = useState({ filter: false, menu: false, info: false, chat: false, bell: false })
  const [spin, setSpin] = useState(false)
  const [selRow, setSelRow] = useState(null)
  const [pressed, setPressed] = useState(null)
  const fileRef = useRef(null)

  useEffect(() => {
    const fit = () => {
      const w = window.innerWidth, h = window.innerHeight
      const sc = Math.min(w / 1920, h / 1080)
      setScale(sc)
      // centre the scaled 1920x1080 stage in the window, both horizontally and vertically
      setOffset({ x: Math.max(0, (w - 1920 * sc) / 2), y: Math.max(0, (h - 1080 * sc) / 2) })
    }
    fit()
    window.addEventListener('resize', fit)
    return () => window.removeEventListener('resize', fit)
  }, [])

  const toggle = (k) => setToggles((t) => ({ ...t, [k]: !t[k] }))
  const press = (k) => { setPressed(k); setTimeout(() => setPressed(null), 160) }
  const refresh = () => {
    setSpin(true); setChartTab(0); setVariant(0); setHover(11); setSelRow(null)
    setToggles({ filter: false, menu: false, info: false, chat: false, bell: false })
    setTimeout(() => setSpin(false), 600)
  }

  const key = CHART_TAB_KEYS[chartTab]
  const ys = CHART_SERIES[key].map((y) => BASE - (BASE - y) * VARIANT_SCALE[variant])
  const pts = CHART_XS.map((x, i) => [x, ys[i]])
  const line = smooth(pts)
  const area = `${line} L${pts[pts.length - 1][0]},664 L${pts[0][0]},664 Z`
  const hx = pts[hover][0], hy = pts[hover][1]
  const hv = Math.round(((BASE - hy) * 300) / 137)

  const onChartMove = (e) => {
    const r = e.currentTarget.getBoundingClientRect()
    const x = (e.clientX - r.left) / scale + 404
    let best = 0
    CHART_XS.forEach((cx, i) => { if (Math.abs(cx - x) < Math.abs(CHART_XS[best] - x)) best = i })
    setHover(best)
  }

  const NavItem = ({ it }) => (
    <button className={`nav-item ${activeNav === it.id ? 'active' : ''}`}
      style={{ left: it.left - 14, top: it.top - 10, gap: it.gap }} onClick={() => setActiveNav(it.id)}>
      <Icon name={it.icon} size={it.icon === 'grid' ? 27 : 24} stroke={1.5} style={{ marginLeft: 14 }} />
      <span>{it.label}</span>
    </button>
  )

  return (
    <div className="viewport">
      <div className="stage" style={{ transform: `translate(${offset.x}px, ${offset.y}px) scale(${scale})` }}>
        {/* ---------- top-left brand / quick search ---------- */}
        <div className="abs card r20" style={at(20, 20, 360, 192)} />
        <div className="abs logo-mark" style={at(42, 45, 44, 44)}>
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round"><path d="M16.5 6.5c-1-1.3-2.4-2-4.2-2-2.6 0-4 1.4-4 3.1 0 4.3 8.2 2 8.2 6.5 0 1.9-1.8 3.4-4.3 3.4-2 0-3.6-.8-4.6-2.2" /></svg>
        </div>
        <div className="abs brand" style={{ left: 99, top: 55 }}>Stechgrow</div>
        <button className="abs ibtn" style={at(333, 60, 31, 31)} onClick={() => press('panel')}>
          <Icon name="panel" size={27} stroke={1.5} />
        </button>
        <label className="abs qsearch" style={at(42, 126, 320, 59)}>
          <span className="qsearch-ico"><Icon name="search" size={18} stroke={1.8} /></span>
          <input placeholder="AI Quick Search" />
        </label>

        {/* ---------- top bar ---------- */}
        <button className={`abs card r20 shadow tbtn ${pressed === 'upload' ? 'press' : ''}`} style={at(404, 19, 170, 86)}
          onClick={() => { press('upload'); fileRef.current?.click() }}>
          <Icon name="upload" size={24} stroke={1.6} />
          <span>Upload</span>
        </button>
        <input ref={fileRef} type="file" hidden />
        <label className="abs card r20 shadow gsearch" style={at(598, 20, 496, 86)}>
          <Icon name="search" size={23} stroke={1.8} />
          <input placeholder="Search for anything" />
        </label>
        <button className={`abs r20 shadow grad ${toggles.chat ? 'on-ring' : ''}`} style={at(1601, 21, 86, 86)} onClick={() => toggle('chat')}>
          <Icon name="chat" size={26} stroke={1.8} />
        </button>
        <button className={`abs card r20 shadow tbtn center ${toggles.bell ? 'on-ring' : ''}`} style={at(1708, 20, 86, 86)} onClick={() => toggle('bell')}>
          <Icon name="bell" size={31} stroke={1.5} />
        </button>
        <div className="abs avatar" style={at(1814, 20, 86, 86)}>
          <div className="avatar-img" />
        </div>
        <div className="abs online" style={at(1881, 87, 19, 19)} />

        <h1 className="abs title" style={{ left: 400, top: 128 }}>Risk Detection &amp; Business Heath</h1>

        <button className={`abs card r10 sq ${toggles.filter ? 'sq-on' : ''}`} style={at(1320, 143.5, 63, 63)} onClick={() => toggle('filter')}><Icon name="sliders" size={24} stroke={1.5} /></button>
        <button className={`abs card r10 sq ${toggles.menu ? 'sq-on' : ''}`} style={at(1398, 143.5, 63, 63)} onClick={() => toggle('menu')}><Icon name="menu" size={24} stroke={1.5} /></button>
        <button className="abs card r10 sq" style={at(1476, 143.5, 63, 63)} onClick={refresh}>
          <Icon name="refresh" size={30} stroke={1.2} style={{ transition: 'transform .6s', transform: spin ? 'rotate(360deg)' : 'none' }} />
        </button>
        <button className={`abs card r10 sq ${toggles.info ? 'sq-on' : ''}`} style={at(1554, 143.5, 63, 63)} onClick={() => toggle('info')}><Icon name="info" size={24} stroke={1.5} /></button>
        <button className={`abs r10 advisory ${pressed === 'adv' ? 'press' : ''}`} style={at(1631, 143.5, 268.5, 63)} onClick={() => press('adv')}>
          <Icon name="flag" size={28} color="#000" stroke={1.4} />
          <span>Get Advisory</span>
        </button>

        {/* ---------- KPI cards ---------- */}
        {KPI_CARDS.map((c, i) => (
          <div key={i}>
            <div className="abs card r10" style={at(c.left, 230.3, 362.6, 149.3)} />
            <div className="h24" style={{ left: c.titleLeft, top: 253.4 }}>{c.title}</div>
            <button className="abs arrowbtn" style={{ left: c.left + 308, top: 253 }} onClick={() => press('k' + i)}>
              <Icon name="arrow" size={24} stroke={1.6} />
            </button>
            <div className="big" style={{ left: c.valueLeft, top: 299 }}>{c.value}</div>
            {c.badges.map((b, j) => {
              const offset = c.value.length === 1 ? 0 : c.value.length === 2 ? 0 : 0
              const startX = c.valueLeft + (c.value === '78' ? 66 : c.value === '13' ? 52 : c.value === '87%' ? 97 : 98) + (j === 1 ? 92 : 0)
              return <span key={j} className={`badge ${b.c}`} style={{ left: startX + offset, top: 319, width: b.w }}>{b.t}</span>
            })}
            {c.delta && (
              <div className="delta" style={{ left: 667, top: 320 }}>
                <Icon name="up" size={22} color="#54f4a7" stroke={2} />
                <span>{c.delta}</span>
              </div>
            )}
          </div>
        ))}

        {/* ---------- Business Metrics chart ---------- */}
        <div className="abs card r10" style={at(406, 397, 1072, 348.5)} />
        <div className="h24" style={{ left: 424, top: 417 }}>Business Metrics</div>
        <button className="abs arrowbtn" style={{ left: 1418, top: 424 }} onClick={() => press('c')}><Icon name="arrow" size={24} stroke={1.6} /></button>

        {CHART_TABS.map((t, i) => (
          <button key={t} className={`abs pill-tab ${chartTab === i ? 'active-blue' : ''}`}
            style={at(CHART_TAB_X[i], 462.2, CHART_TAB_W[i], 37)} onClick={() => { setChartTab(i); setHover(11) }}>{t}</button>
        ))}

        <div className="ylab" style={{ left: 427, top: 515.5 }}>300</div>
        <div className="ylab" style={{ left: 427, top: 560.5 }}>200</div>
        <div className="ylab" style={{ left: 427, top: 606.5 }}>100</div>
        <div className="ylab" style={{ left: 427, top: 678 }}>30D 14D</div>

        <svg className="abs chart-svg" viewBox="0 0 1920 1080" style={{ left: 0, top: 0, width: 1920, height: 1080 }}>
          <defs>
            <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#5353f6" stopOpacity=".55" />
              <stop offset="1" stopColor="#5353f6" stopOpacity=".05" />
            </linearGradient>
          </defs>
          {[524, 569, 615, 661].map((y, i) => (<line key={y} x1={[442, 442, 440, 437][i]} x2={[442, 442, 440, 437][i] + 1003} y1={y} y2={y} stroke="#3a3a3a" strokeWidth="1" />))}
          <path d={area} fill="url(#fill)" />
          <path d={line} fill="none" stroke="#5353f6" strokeWidth="3" strokeLinecap="round" />
          {DOT_INDEXES.map((i) => (
            <g key={i}>
              <line x1={pts[i][0]} x2={pts[i][0]} y1={pts[i][1]} y2={663} stroke="#a89bd8" strokeWidth="1" strokeDasharray="3 3" />
              <circle cx={pts[i][0]} cy={pts[i][1]} r="8" fill="#ff8330" />
            </g>
          ))}
          <line x1={hx} x2={hx} y1={hy} y2={663} stroke="#a89bd8" strokeWidth="1" strokeDasharray="3 3" />
          <rect x="404" y="500" width="1075" height="170" fill="transparent" style={{ pointerEvents: 'all' }}
            onMouseMove={onChartMove} onMouseLeave={() => setHover(11)} />
        </svg>
        <div className="tip" style={{ left: hx - 25 + (hx > 1420 ? 0 : 0), top: hy - 20 }}>{hv}</div>

        {VARIANTS.map((t, i) => (
          <button key={t} className={`abs pill-tab sm ${variant === i ? 'active-grey' : ''}`}
            style={at(VARIANT_X[i], 683.5, VARIANT_W[i], 37)} onClick={() => setVariant(i)}>{t}</button>
        ))}

        {/* ---------- Business Stability ---------- */}
        <div className="abs card r10" style={at(1490.8, 395, 409.2, 348.5)} />
        <div className="h24" style={{ left: 1509, top: 414 }}>Business Stability</div>
        <button className="abs arrowbtn" style={{ left: 1845, top: 414 }} onClick={() => press('s')}><Icon name="arrow" size={24} stroke={1.6} /></button>
        <div className="big" style={{ left: 1509, top: 460 }}>72%</div>
        <span className="badge yellow" style={{ left: 1607, top: 478, width: 93, height: 28 }}>Moderate</span>
        {STABILITY.map((s, i) => {
          const y = [562, 602, 642, 682][i]
          const by = [562, 604, 644, 684][i]
          return (
            <div key={s.label}>
              <span className="legend-dot" style={{ left: 1507, top: y, borderColor: s.color }}><i style={{ background: s.color }} /></span>
              <div className="leg" style={{ left: 1535, top: y + 1 }}>{s.label}</div>
              <div className="abs bar" style={at(1664, by, 214, 16)}>
                <div className="bar-fill" style={{ width: s.w, background: s.color }} />
                <div className="bar-end" style={{ left: s.w - 1 }} />
              </div>
              <div className="pct" style={{ left: 1671, top: by + 2 }}>{s.pct}</div>
            </div>
          )
        })}

        {/* ---------- Business Metrics table ---------- */}
        <div className="abs card r10" style={at(404, 760, 1072, 300)} />
        <div className="h24" style={{ left: 424, top: 787 }}>Business Metrics</div>
        <button className="abs arrowbtn" style={{ left: 1417, top: 785 }} onClick={() => press('t')}><Icon name="arrow" size={24} stroke={1.6} /></button>
        {[['Risk Type', 427], ['Metric', 854.8], ['Severity', 1063.9], ['Business Impact', 1286]].map(([t, x]) => (
          <div key={t} className="th" style={{ left: x, top: 841.5 }}>{t}</div>
        ))}
        <div className="abs rows" style={at(424, 893.5, 1052, 150)}>
          {TABLE_ROWS.map((r, i) => (
            <div key={i} className={`row ${selRow === i ? 'sel' : ''}`} onClick={() => setSelRow(selRow === i ? null : i)}>
              <span className="row-ico"><Icon name="clipboard" size={24} stroke={1.5} /></span>
              <span className="c name">{r.name}</span>
              <span className="c arrow-ico"><Icon name={r.dir} size={24} color={r.dir === 'up' ? '#54f4a7' : '#ff007d'} stroke={1.6} /></span>
              <span className="c metric">{r.metric}</span>
              <span className={`sev ${r.severity === 'High' ? 'high' : 'med'}`}>{r.severity}</span>
              <span className="c est">{r.est}</span>
            </div>
          ))}
        </div>

        {/* ---------- AI Insight ---------- */}
        <div className="abs card r10" style={at(1490.8, 760, 409.2, 300)} />
        <div className="h24" style={{ left: 1509, top: 780 }}>AI Insight</div>
        <p className="insight" style={{ left: 1509, top: 851 }}>
          Revenue decline observed in Subscription Plan B, correlation with increased churn in Segment B,  adjust retention offers to mitgate impact.
        </p>
        <button className={`abs detail ${pressed === 'detail' ? 'press' : ''}`} style={at(1509, 987.2, 177, 40.6)} onClick={() => press('detail')}>View Detailed Analysis</button>

        {/* ---------- Sidebar ---------- */}
        <div className="abs card r20" style={at(20, 232, 360, 828)} />
        {NAV_TOP.map((it) => <NavItem key={it.id} it={it} />)}
        {NAV_BOTTOM.map((it) => <NavItem key={it.id} it={it} />)}
      </div>
    </div>
  )
}
