import React, { useState, useMemo } from 'react';
import Sidebar from './components/Sidebar';
import TopToolbar from './components/TopToolbar';
import DatasetOverview from './components/DatasetOverview';
import UploadModal from './components/UploadModal';
import { createDefaultDataset } from './data/sampleDatasets';
import { exportDatasetToFile } from './utils/datasetParser';
import './App.css';

export function App() {
  const [baseDataset, setBaseDataset] = useState(() => createDefaultDataset());
  const [activeDataset, setActiveDataset] = useState(() => createDefaultDataset());
  const [searchQuery, setSearchQuery] = useState('');
  const [isPreviewExpanded, setIsPreviewExpanded] = useState(false);
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);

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
    setBaseDataset(newDataset);
    setActiveDataset({
      ...newDataset,
      rows: newDataset.rows.map((r) => ({ ...r })),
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

  const handleDownload = () => {
    exportDatasetToFile(activeDataset);
  };

  const handleViewAllData = () => {
    setIsPreviewExpanded((prev) => !prev);
  };

  return (
    <div className="stechgrow-os-layout">
      <Sidebar />

      <main className="stechgrow-main-viewport" aria-label="Main Content Area">
        <TopToolbar
          onUploadClick={() => setIsUploadModalOpen(true)}
          searchQuery={searchQuery}
          onSearch={setSearchQuery}
          onSearchSubmit={setSearchQuery}
          onRefresh={handleRefresh}
        />

        <DatasetOverview
          dataset={activeDataset}
          filteredRows={filteredRows}
          searchQuery={searchQuery}
          isPreviewExpanded={isPreviewExpanded}
          onDownload={handleDownload}
          onViewAllData={handleViewAllData}
        />
      </main>

      <UploadModal
        isOpen={isUploadModalOpen}
        onClose={() => setIsUploadModalOpen(false)}
        onDatasetLoaded={handleDatasetLoaded}
      />
    </div>
  );
}

export default App;
