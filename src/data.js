export const NAV_TOP = [
  { id: 'dashboard', label: 'Dashboard', icon: 'grid', top: 265.69, left: 60, gap: 30 },
  { id: 'eda', label: 'Exploratory Data Analysis', icon: 'chart', top: 329.69, left: 60, gap: 30 },
  { id: 'da', label: 'Data Analysis', icon: 'chart2', top: 393.69, left: 60, gap: 30 },
  { id: 'risk', label: 'Risk Detection & Health', icon: 'asterisk', top: 455, left: 58, gap: 25 },
  { id: 'advisory', label: 'Advisory Recommendation', icon: 'check', top: 521.69, left: 60, gap: 28 },
  { id: 'report', label: 'Report', icon: 'clipboard', top: 585.69, left: 60, gap: 28 },
  { id: 'employee', label: 'Employee Dashboard', icon: 'grid', top: 649.69, left: 60, gap: 25 },
]
export const NAV_BOTTOM = [
  { id: 'prefs', label: 'Preferences', icon: 'sliders', top: 795.86, left: 60, gap: 28 },
  { id: 'theme', label: 'Theme', icon: 'palette', top: 859.86, left: 60, gap: 28 },
  { id: 'help', label: 'Help & Support', icon: 'headphone', top: 923.86, left: 60, gap: 28 },
  { id: 'settings', label: 'Settings', icon: 'gear', top: 987.86, left: 60, gap: 28 },
]

export const KPI_CARDS = [
  { left: 404, title: 'Performance Score', titleLeft: 424, value: '78', valueLeft: 424, badges: [{ t: 'Stable', c: 'yellow', w: 76 }], delta: '+4.8%' },
  { left: 782, title: 'Anomalies Detected ', titleLeft: 802, value: '13', valueLeft: 803, badges: [{ t: '4 High', c: 'red', w: 76 }, { t: '6 Medium', c: 'yellow', w: 85 }] },
  { left: 1160, title: 'Customer Retention Rate', titleLeft: 1181, value: '87%', valueLeft: 1181, badges: [{ t: 'Stable', c: 'yellow', w: 76 }] },
  { left: 1537, title: 'AI Confidence', titleLeft: 1559, value: '94%', valueLeft: 1559, badges: [{ t: '4 High', c: 'red', w: 76 }] },
]

export const CHART_XS = [444, 520, 600, 709, 800, 890, 978, 1070, 1160, 1254, 1340, 1443]
export const CHART_SERIES = {
  Revenue: [640, 646, 652, 633, 588, 574, 604, 566, 553, 536, 568, 573.5],
  'Customer churn': [628, 636, 622, 640, 612, 596, 622, 590, 604, 566, 584, 596],
  Conversion: [650, 638, 642, 618, 626, 596, 584, 606, 574, 590, 556, 570],
  Acquisition: [632, 622, 640, 628, 604, 612, 590, 576, 598, 560, 548, 558],
}
export const CHART_TABS = ['Revnue ', 'Customer churn', 'Conversion', 'Acquisition']
export const CHART_TAB_KEYS = ['Revenue', 'Customer churn', 'Conversion', 'Acquisition']
export const CHART_TAB_W = [95.13, 177.18, 129.58, 129.58]
export const CHART_TAB_X = [424, 532.35, 722.75, 865.56]
export const VARIANTS = ['Risk Score', 'Revenue Impact', 'Churn Pattern']
export const VARIANT_X = [1046.79, 1159.39, 1317.23]
export const VARIANT_W = [102.6, 147.84, 125.77]
export const VARIANT_SCALE = [1, 0.88, 1.08]
export const DOT_INDEXES = [3, 6, 9]

export const STABILITY = [
  { label: 'Revenue', pct: '69%', w: 112, color: '#5353f6' },
  { label: 'Customers', pct: '75%', w: 155, color: '#da1d92' },
  { label: 'Stable', pct: '53%', w: 101, color: '#ff8330' },
  { label: 'Offline Sales', pct: '80%', w: 179, color: '#2cd8a1' },
]

export const TABLE_ROWS = [
  { name: 'Stechgorw_Design...', metric: 'Subscription B', dir: 'up', severity: 'High', est: 'Estimated- ₹ 3754' },
  { name: 'Stechgorw_Design...', metric: 'Transaction', dir: 'down', severity: 'Medium', est: 'Estimated- ₹ 3754' },
  { name: 'Stechgorw_Design...', metric: 'Subscription B', dir: 'up', severity: 'High', est: 'Estimated- ₹ 3754' },
  { name: 'Stechgorw_Design...', metric: 'Transaction', dir: 'down', severity: 'Medium', est: 'Estimated- ₹ 3754' },
]
