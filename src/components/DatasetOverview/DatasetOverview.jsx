import React from 'react';
import {
  ClipboardFileIcon,
  ShareIcon,
  DownloadIcon,
  MoreMenuIcon,
} from './DatasetIcons';
import StatCard from './StatCard';
import DataPreview from '../DataPreview';
import FileInformation from '../FileInformation';
import QuickActions from '../QuickActions';
import { createDefaultDataset } from '../../data/sampleDatasets';
import './DatasetOverview.css';

const FALLBACK_DATASET = createDefaultDataset();

export function DatasetOverview({
  dataset = FALLBACK_DATASET,
  filteredRows,
  searchQuery = '',
  isPreviewExpanded = false,
  onShare,
  onDownload,
  onMore,
  onViewAllData,
  onViewInDashboard,
  onRunAnalysis,
  onDownloadReport,
}) {
  const activeDataset = dataset || FALLBACK_DATASET;
  const rowsForPreview = filteredRows ?? activeDataset.rows;

  const handleShareClick = () => {
    console.log('DatasetOverview: Share button clicked');
    if (onShare) onShare();
  };

  const handleDownloadClick = () => {
    if (onDownload) onDownload(activeDataset);
    else console.log('DatasetOverview: Download button clicked');
  };

  const handleMoreClick = () => {
    console.log('DatasetOverview: More button clicked');
    if (onMore) onMore();
  };

  return (
    <section className="dataset-overview-panel" aria-label="Dataset Overview">
      {/* 1. Dataset Header: File Icon */}
      <div className="dataset-file-icon" aria-hidden="true">
        <ClipboardFileIcon size={31.69} />
      </div>

      {/* 2. Dataset Title */}
      <h1 className="dataset-title" title={activeDataset.filename}>
        {activeDataset.filename}
      </h1>

      {/* 3. Dataset Subtitle */}
      <p className="dataset-subtitle" title={activeDataset.subtitle}>
        {activeDataset.subtitle}
      </p>

      {/* 4. Analyzed Badge */}
      <div className="dataset-analyzed-badge">
        <span>{activeDataset.status}</span>
      </div>

      {/* 5. Upper-Right Action Buttons */}
      <button
        type="button"
        className="dataset-action-btn dataset-btn-share"
        onClick={handleShareClick}
        aria-label="Share Dataset"
        title="Share"
      >
        <ShareIcon size={24} />
        <span>Share</span>
      </button>

      <button
        type="button"
        className="dataset-action-btn dataset-btn-download"
        onClick={handleDownloadClick}
        aria-label="Download Dataset"
        title="Download"
      >
        <DownloadIcon size={24.2} />
        <span>Download</span>
      </button>

      <button
        type="button"
        className="dataset-action-btn dataset-btn-more"
        onClick={handleMoreClick}
        aria-label="More Options"
        title="More"
      >
        <MoreMenuIcon size={24} />
      </button>

      {/* 6. Four Statistics Cards */}
      {/* Card 1: Total Rows */}
      <StatCard
        className="stat-card-rows"
        label="Total Rows"
        value={activeDataset.stats.rows.value}
        supportingText={activeDataset.stats.rows.supportingText}
        change={activeDataset.stats.rows.change}
        changeColor={activeDataset.stats.rows.changeColor}
      />

      {/* Card 2: Total Columns */}
      <StatCard
        className="stat-card-columns"
        label="Total Columns"
        value={activeDataset.stats.columns.value}
        supportingText={activeDataset.stats.columns.supportingText}
        additionalValue={activeDataset.stats.columns.additionalValue}
        additionalValueColor={activeDataset.stats.columns.additionalValueColor}
      />

      {/* Card 3: File Size */}
      <StatCard
        className="stat-card-filesize"
        label="File Size"
        value={activeDataset.stats.fileSize.value}
        supportingText={activeDataset.stats.fileSize.supportingText}
        additionalValue={activeDataset.stats.fileSize.additionalValue}
        additionalValueColor={activeDataset.stats.fileSize.additionalValueColor}
      />

      {/* Card 4: Data Quality */}
      <StatCard
        className="stat-card-quality"
        label="Data Quality"
        value={activeDataset.stats.quality.value}
        supportingText={activeDataset.stats.quality.supportingText}
        change={activeDataset.stats.quality.change}
        changeColor={activeDataset.stats.quality.changeColor}
      />

      {/* 7. Data Preview Section */}
      <DataPreview
        columns={activeDataset.columns}
        rows={rowsForPreview}
        totalRowCount={activeDataset.rows.length}
        isExpanded={isPreviewExpanded}
        searchQuery={searchQuery}
        isDefaultDataset={activeDataset.isDefault}
        onViewAll={onViewAllData}
      />

      {/* 8. Right Column: File Information and Quick Actions */}
      <aside className="dataset-right-column" aria-label="Dataset Details and Actions">
        <FileInformation data={activeDataset.fileInfo} />
        <QuickActions
          onViewInDashboard={onViewInDashboard}
          onRunAnalysis={onRunAnalysis}
          onDownloadReport={onDownloadReport}
        />
      </aside>
    </section>
  );
}

export default DatasetOverview;
