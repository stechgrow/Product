import React, { useState, useMemo, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import TopToolbar from './components/TopToolbar';
import DatasetOverview from './components/DatasetOverview';
import DashboardView from './components/DashboardView';
import UploadModal from './components/UploadModal';
import ShareModal from './components/ShareModal';
import { createDefaultDataset } from './data/sampleDatasets';
import {
  exportDatasetToFile,
  downloadDatasetReport,
  buildRowComparisonStats,
} from './utils/datasetParser';
import { analyzeDataset } from './utils/datasetAnalytics';
import './App.css';

export function App() {
  const [baseDataset, setBaseDataset] = useState(() => createDefaultDataset());
  const [activeDataset, setActiveDataset] = useState(() => createDefaultDataset());
  const [previousDatasetMeta, setPreviousDatasetMeta] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isPreviewExpanded, setIsPreviewExpanded] = useState(false);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isShareModalOpen, setIsShareModalOpen] = useState(false);
  const [theme, setTheme] = useState('dark');
  const [activeView, setActiveView] = useState('data-management');
  const [activeSidebarItem, setActiveSidebarItem] = useState(null);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const filteredRows = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    if (!query) return activeDataset.rows;

    return activeDataset.rows.filter((row) => {
      if (String(row.__rowId ?? '').includes(query)) return true;
      return activeDataset.columns.some((col) =>
        String(row[col] ?? '').toLowerCase().includes(query)
      );
    });
  }, [activeDataset, searchQuery]);

  const handleDatasetLoaded = (newDataset) => {
    if (!newDataset) return;

    const prevRowCount = !activeDataset.isDefault
      ? activeDataset.rows.length
      : previousDatasetMeta?.rowCount ?? null;

    if (!activeDataset.isDefault) {
      setPreviousDatasetMeta({
        fileName: activeDataset.filename,
        rowCount: activeDataset.rows.length,
        columnCount: activeDataset.columns.length,
      });
    }

    const updatedStats = newDataset.isDefault
      ? newDataset.stats
      : {
          ...newDataset.stats,
          rows: buildRowComparisonStats(newDataset.rows.length, prevRowCount),
        };

    const nextDataset = {
      ...newDataset,
      stats: updatedStats,
      rows: newDataset.rows.map((r) => ({ ...r })),
    };

    setBaseDataset(nextDataset);
    setActiveDataset({
      ...nextDataset,
      rows: nextDataset.rows.map((r) => ({ ...r })),
    });
    setSearchQuery('');
    setIsPreviewExpanded(false);
  };

  const handleRefresh = () => {
    setActiveDataset({
      ...baseDataset,
      rows: baseDataset.rows.map((r) => ({ ...r })),
    });
    setSearchQuery('');
    setIsPreviewExpanded(false);
  };

  const handleRunAnalysis = () => {
    setActiveDataset((prev) => {
      const freshAnalytics = analyzeDataset(prev);
      return {
        ...prev,
        analytics: freshAnalytics,
        columnProfiles: freshAnalytics.columnProfiles,
      };
    });
    setActiveView('dashboard');
    setActiveSidebarItem('dashboard');
  };

  const handleDownload = () => {
    exportDatasetToFile(activeDataset);
  };

  const handleDownloadReport = () => {
    downloadDatasetReport(activeDataset);
  };

  const handleViewAllData = (nextExpanded) => {
    setIsPreviewExpanded((prev) =>
      typeof nextExpanded === 'boolean' ? nextExpanded : !prev
    );
  };

  const handleViewInDashboard = () => {
    setActiveView('dashboard');
    setActiveSidebarItem('dashboard');
  };

  const handleBackToDataManagement = () => {
    setActiveView('data-management');
    if (activeSidebarItem === 'dashboard') {
      setActiveSidebarItem(null);
    }
  };

  const handleSidebarItemSelect = (id) => {
    if (id === 'theme') {
      setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
      return;
    }

    setActiveSidebarItem(id);
    if (id === 'dashboard') {
      setActiveView('dashboard');
    } else if (activeView === 'dashboard') {
      setActiveView('data-management');
    }
  };

  return (
    <div className="stechgrow-os-layout">
      <Sidebar
        activeItem={activeSidebarItem}
        onItemSelect={handleSidebarItemSelect}
        theme={theme}
      />

      <main className="stechgrow-main-viewport" aria-label="Main Content Area">
        <TopToolbar
          onBack={activeView === 'dashboard' ? handleBackToDataManagement : undefined}
          onUploadClick={() => setIsUploadModalOpen(true)}
          searchQuery={searchQuery}
          onSearch={setSearchQuery}
          onSearchSubmit={setSearchQuery}
          onRefresh={handleRefresh}
        />

        {activeView === 'dashboard' ? (
          <DashboardView
            dataset={activeDataset}
            filteredRows={filteredRows}
            searchQuery={searchQuery}
            onBackToDataManagement={handleBackToDataManagement}
            onDownloadReport={handleDownloadReport}
          />
        ) : (
          <DatasetOverview
            dataset={activeDataset}
            filteredRows={filteredRows}
            searchQuery={searchQuery}
            isPreviewExpanded={isPreviewExpanded}
            onShare={() => setIsShareModalOpen(true)}
            onDownload={handleDownload}
            onViewAllData={handleViewAllData}
            onViewInDashboard={handleViewInDashboard}
            onRunAnalysis={handleRunAnalysis}
            onDownloadReport={handleDownloadReport}
          />
        )}
      </main>

      <UploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onDatasetLoaded={handleDatasetLoaded}
      />

      <ShareModal
        isOpen={isShareModalOpen}
        onClose={() => setIsShareModalOpen(false)}
        dataset={activeDataset}
      />
    </div>
  );
}

export default App;
