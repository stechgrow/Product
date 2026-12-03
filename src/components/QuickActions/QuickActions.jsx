import React from 'react';
import vectorIcon from '../../assets/Vector.svg';
import calendarAnalysisIcon from '../../assets/hugeicons_calendar-analysis.svg';
import downloadIcon from '../../assets/download [Neaticons].svg';
import './QuickActions.css';

export const DashboardViewIcon = ({ size = 22 }) => (
  <img
    src={vectorIcon}
    alt=""
    width={size}
    height={size}
    style={{ display: 'block', objectFit: 'contain' }}
    draggable={false}
  />
);

export const RunAnalysisIcon = ({ size = 24 }) => (
  <img
    src={calendarAnalysisIcon}
    alt=""
    width={size}
    height={size}
    style={{ display: 'block', objectFit: 'contain' }}
    draggable={false}
  />
);

export const DownloadReportIcon = ({ size = 24.2 }) => (
  <img
    src={downloadIcon}
    alt=""
    width={size}
    height={size}
    style={{ display: 'block', objectFit: 'contain' }}
    draggable={false}
  />
);

export function QuickActions({
  onViewInDashboard,
  onRunAnalysis,
  onDownloadReport,
}) {
  const handleViewDashboard = () => {
    console.log('QuickActions: View in Dashboard clicked');
    if (onViewInDashboard) onViewInDashboard();
  };

  const handleRunAnalysis = () => {
    console.log('QuickActions: Run Analysis clicked');
    if (onRunAnalysis) onRunAnalysis();
  };

  const handleDownloadReport = () => {
    console.log('QuickActions: Download Report clicked');
    if (onDownloadReport) onDownloadReport();
  };

  return (
    <div className="quick-actions-card" role="region" aria-label="Quick Actions">
      {/* 1. Header */}
      <div className="quick-actions-header">
        <h2 className="quick-actions-title">Quick Actions</h2>
      </div>

      {/* 2. Three Buttons */}
      <div className="quick-actions-list">
        <button
          type="button"
          className="quick-action-btn"
          onClick={handleViewDashboard}
          aria-label="View in Dashboard"
        >
          <span className="quick-action-btn-icon" aria-hidden="true">
            <DashboardViewIcon size={22} />
          </span>
          <span className="quick-action-btn-label">View in Dashboard</span>
        </button>

        <button
          type="button"
          className="quick-action-btn"
          onClick={handleRunAnalysis}
          aria-label="Run Analysis"
        >
          <span className="quick-action-btn-icon" aria-hidden="true">
            <RunAnalysisIcon size={24} />
          </span>
          <span className="quick-action-btn-label">Run Analysis</span>
        </button>

        <button
          type="button"
          className="quick-action-btn"
          onClick={handleDownloadReport}
          aria-label="Download Report"
        >
          <span className="quick-action-btn-icon" aria-hidden="true">
            <DownloadReportIcon size={24.2} />
          </span>
          <span className="quick-action-btn-label">Download Report</span>
        </button>
      </div>
    </div>
  );
}

export default QuickActions;
