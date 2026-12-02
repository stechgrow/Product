import { useEffect, useState } from 'react';
import SidebarTopCard from './components/SidebarTopCard';
import SidebarNavCard from './components/SidebarNavCard';
import UploadCard from './components/UploadCard';
import TopSearchBar from './components/TopSearchBar';
import AiButton from './components/AiButton';
import NotificationButton from './components/NotificationButton';
import ProfileAvatar from './components/ProfileAvatar';
import DetectRiskButton from './components/DetectRiskButton';
import ActionToolbar from './components/ActionToolbar';
import type { DashboardPeriod } from './components/ActionToolbar';
import TotalSalesCard from './components/TotalSalesCard';
import TotalProfitCard from './components/TotalProfitCard';
import TotalUnitSoldCard from './components/TotalUnitSoldCard';
import CountriesCard from './components/CountriesCard';
import BusinessSummary, { chartTitles, chartId } from './components/BusinessSummary';
import { demoMetrics, formatMetric, parseMetrics } from './metrics';
import './App.css';

export default function App() {
  const [activeTab, setActiveTab] = useState('Dashboard');
  const [collapsed, setCollapsed] = useState(() => window.innerWidth < 900);
  const [metrics, setMetrics] = useState(demoMetrics);
  const [query, setQuery] = useState('');
  const [aiQuery, setAiQuery] = useState('');
  // Selected period is the integration input; current JSON metrics are undated totals.
  const [period, setPeriod] = useState<DashboardPeriod | null>(null);
  const [chartTarget, setChartTarget] = useState<{ title: string } | null>(null);
  useEffect(() => {
    if (!chartTarget) return;
    const target = document.getElementById(chartId(chartTarget.title));
    target?.focus({ preventScroll: true });
    target?.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  }, [chartTarget]);
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(false);
  const cards = [
    { label: 'Total Sales', value: metrics.sales, Component: TotalSalesCard },
    { label: 'Total Profit', value: metrics.profit, Component: TotalProfitCard },
    { label: 'Total Unit Sold', value: metrics.units, Component: TotalUnitSoldCard },
    { label: 'Countries', value: metrics.countries, Component: CountriesCard },
  ];
  const term = query.trim().toLowerCase();
  const visible = cards.filter(c => c.label.toLowerCase().includes(term));
  async function loadFile(files: File[]) {
    if (!files[0]) return;
    setLoading(true); setNotice('');
    try { setMetrics(parseMetrics(await files[0].text())); setActiveTab('Dashboard'); setNotice('Local metrics loaded.'); }
    catch (error) { setNotice(error instanceof Error ? error.message : 'Unable to read metrics.'); }
    finally { setLoading(false); }
  }
  function search(value: string) { setQuery(value); setActiveTab('Dashboard'); }
  return <div className="dashboard-shell">
    <aside className={`dashboard-sidebar${collapsed ? " is-collapsed" : ""}`}>
      <SidebarTopCard isCollapsed={collapsed} onToggle={() => setCollapsed(v => !v)} searchValue={aiQuery} onSearchChange={setAiQuery} />
      <SidebarNavCard activeTab={activeTab} onTabChange={setActiveTab} isCollapsed={collapsed} />
    </aside>
    <main className="dashboard-main">
      <header className="dashboard-header">
        <UploadCard accept=".json,application/json" disabled={loading} onFilesSelected={loadFile} title="Load local metrics JSON" />
        <TopSearchBar value={query} onChange={e => search(e.target.value)} placeholder="Search for anything" />
        <AiButton className="ml-auto" onClick={() => setNotice('AI assistant awaits team integration.')} />
        <NotificationButton onClick={() => setNotice('Notifications service is not connected.')} />
        <ProfileAvatar onClick={() => setNotice('Profile service is not connected.')} />
      </header>
      <div className="dashboard-heading"><h1>{activeTab}</h1>{activeTab === 'Dashboard' && <div className="dashboard-actions">
        <ActionToolbar period={period} onPeriodChange={setPeriod} onChartSelect={title => { setQuery(''); setChartTarget({ title }); }} onRefreshClick={() => { setQuery(''); setPeriod(null); setNotice(''); }} />
        <DetectRiskButton onDetectRisk={() => setActiveTab('Risk Detection & Health')} />
      </div>}</div>
      {notice && <div className="notice" role="status">{notice}<button onClick={() => setNotice('')} aria-label="Dismiss message">×</button></div>}
      {activeTab === 'Dashboard' ? <>
        <section className="kpi-grid" aria-label="Key business metrics">{visible.map(({label,value,Component}) => <Component key={label} count={formatMetric(value)} />)}</section>
        {!visible.length && !chartTitles.some(t => t.toLowerCase().includes(term)) && <p role="status">No matching dashboard items.</p>}
        <BusinessSummary query={term} />
      </> : null}
    </main>
  </div>;
}
