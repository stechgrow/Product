import React, { useMemo } from 'react';
import { ClipboardFileIcon, TrendUpIcon } from '../DatasetOverview/DatasetIcons';
import { analyzeDataset } from '../../utils/datasetAnalytics';
import './DashboardView.css';

export function DashboardView({
  dataset,
  filteredRows,
  searchQuery = '',
  onBackToDataManagement,
  onDownloadReport,
}) {
  const rowsToAnalyze = filteredRows ?? dataset.rows;
  const analytics = useMemo(
    () => analyzeDataset(dataset, rowsToAnalyze),
    [dataset, rowsToAnalyze]
  );

  const isFiltered = searchQuery.trim().length > 0;

  return (
    <section className="dashboard-view-panel" aria-label="Dataset Dashboard">
      {/* Header matching DatasetOverview styling */}
      <div className="dashboard-header">
        <div className="dashboard-header-left">
          <div className="dashboard-file-icon" aria-hidden="true">
            <ClipboardFileIcon size={31.69} />
          </div>
          <div className="dashboard-title-group">
            <div className="dashboard-title-row">
              <h1 className="dashboard-title" title={dataset.filename}>
                {dataset.filename} — Dashboard
              </h1>
              <div className="dashboard-status-badge">
                <span>{dataset.status}</span>
              </div>
            </div>
            <p className="dashboard-subtitle">
              {isFiltered
                ? `Filtered view: ${rowsToAnalyze.length} of ${dataset.rows.length} rows matching "${searchQuery.trim()}"`
                : dataset.subtitle}
            </p>
          </div>
        </div>

        <div className="dashboard-header-actions">
          <button
            type="button"
            className="dashboard-action-btn"
            onClick={onDownloadReport}
            aria-label="Download Report"
          >
            <span>Download Report</span>
          </button>
          <button
            type="button"
            className="dashboard-action-btn dashboard-action-btn-primary"
            onClick={onBackToDataManagement}
            aria-label="Back to Data Management"
          >
            <span>Back to Data Management</span>
          </button>
        </div>
      </div>

      {/* Top KPI Cards from existing dataset.stats */}
      <div className="dashboard-kpi-grid">
        <div className="dashboard-kpi-card">
          <div className="dashboard-kpi-header">
            <span className="dashboard-kpi-label">Total Rows</span>
            <div className="dashboard-kpi-divider" aria-hidden="true" />
          </div>
          <div className="dashboard-kpi-value">{dataset.stats.rows.value}</div>
          <div className="dashboard-kpi-bottom">
            <span className="dashboard-kpi-supporting">{dataset.stats.rows.supportingText}</span>
            {dataset.stats.rows.change && (
              <span
                className="dashboard-kpi-change"
                style={{ color: dataset.stats.rows.changeColor }}
              >
                <TrendUpIcon size={12} color={dataset.stats.rows.changeColor} />
                <span>{dataset.stats.rows.change}</span>
              </span>
            )}
          </div>
        </div>

        <div className="dashboard-kpi-card">
          <div className="dashboard-kpi-header">
            <span className="dashboard-kpi-label">Total Columns</span>
            <div className="dashboard-kpi-divider" aria-hidden="true" />
          </div>
          <div className="dashboard-kpi-value">{dataset.stats.columns.value}</div>
          <div className="dashboard-kpi-bottom">
            <span className="dashboard-kpi-supporting">{dataset.stats.columns.supportingText}</span>
            {dataset.stats.columns.additionalValue && (
              <span
                className="dashboard-kpi-additional"
                style={{ color: dataset.stats.columns.additionalValueColor }}
              >
                {dataset.stats.columns.additionalValue}
              </span>
            )}
          </div>
        </div>

        <div className="dashboard-kpi-card">
          <div className="dashboard-kpi-header">
            <span className="dashboard-kpi-label">File Size</span>
            <div className="dashboard-kpi-divider" aria-hidden="true" />
          </div>
          <div className="dashboard-kpi-value">{dataset.stats.fileSize.value}</div>
          <div className="dashboard-kpi-bottom">
            <span className="dashboard-kpi-supporting">{dataset.stats.fileSize.supportingText}</span>
            {dataset.stats.fileSize.additionalValue && (
              <span
                className="dashboard-kpi-additional"
                style={{ color: dataset.stats.fileSize.additionalValueColor }}
              >
                {dataset.stats.fileSize.additionalValue}
              </span>
            )}
          </div>
        </div>

        <div className="dashboard-kpi-card">
          <div className="dashboard-kpi-header">
            <span className="dashboard-kpi-label">Data Quality</span>
            <div className="dashboard-kpi-divider" aria-hidden="true" />
          </div>
          <div className="dashboard-kpi-value">{dataset.stats.quality.value}</div>
          <div className="dashboard-kpi-bottom">
            <span className="dashboard-kpi-supporting">{dataset.stats.quality.supportingText}</span>
            {dataset.stats.quality.change && (
              <span
                className="dashboard-kpi-change"
                style={{ color: dataset.stats.quality.changeColor }}
              >
                <TrendUpIcon size={12} color={dataset.stats.quality.changeColor} />
                <span>{dataset.stats.quality.change}</span>
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Main Content Grid: Distributions, Numeric Totals, Column Completeness & File Details */}
      <div className="dashboard-content-grid">
        <div className="dashboard-main-col">
          {/* Numeric Summaries Card */}
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <h2 className="dashboard-card-title">Numeric Field Summary</h2>
              <span className="dashboard-card-meta">
                Computed from {analytics.totalRows} loaded rows
              </span>
            </div>

            {analytics.numericColumns.length === 0 ? (
              <p className="dashboard-empty-text">
                No numeric columns detected in the loaded rows.
              </p>
            ) : (
              <div className="dashboard-numeric-grid">
                {analytics.numericColumns.map((col) => (
                  <div className="dashboard-numeric-tile" key={col.name}>
                    <div className="dashboard-numeric-name">{col.name}</div>
                    <div className="dashboard-numeric-total">
                      {col.numericSummary.formattedSum}
                    </div>
                    <div className="dashboard-numeric-stats">
                      <span>Avg: {col.numericSummary.formattedAvg}</span>
                      <span>
                        Range: {col.numericSummary.formattedMin} – {col.numericSummary.formattedMax}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Column Health & Completeness Table */}
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <h2 className="dashboard-card-title">Column Profile &amp; Completeness</h2>
              <span className="dashboard-card-meta">
                {analytics.totalColumns} fields analyzed
              </span>
            </div>

            <div className="dashboard-table-wrap">
              <table className="dashboard-profile-table">
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Type</th>
                    <th>Unique Values</th>
                    <th>Completeness</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.columnProfiles.map((col) => (
                    <tr key={col.name}>
                      <td className="dashboard-col-name">{col.name}</td>
                      <td>{col.type}</td>
                      <td>{col.uniqueCount}</td>
                      <td>
                        <div className="dashboard-completeness-cell">
                          <div className="dashboard-progress-track">
                            <div
                              className="dashboard-progress-fill"
                              style={{ width: `${Math.min(100, col.completeness)}%` }}
                            />
                          </div>
                          <span className="dashboard-completeness-pct">
                            {col.completenessText}
                          </span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Right Side Column: Categorical Distributions & File Info */}
        <div className="dashboard-side-col">
          {analytics.breakdownColumns.map((col) => (
            <div className="dashboard-card" key={col.name}>
              <div className="dashboard-card-header">
                <h2 className="dashboard-card-title">{col.name} Distribution</h2>
                <span className="dashboard-card-meta">{col.uniqueCount} unique</span>
              </div>
              <div className="dashboard-bars-list">
                {col.topValues.map((item) => (
                  <div className="dashboard-bar-item" key={item.value}>
                    <div className="dashboard-bar-row">
                      <span className="dashboard-bar-label" title={item.value}>
                        {item.value}
                      </span>
                      <span className="dashboard-bar-count">
                        {item.count} ({item.percent.toFixed(0)}%)
                      </span>
                    </div>
                    <div className="dashboard-progress-track">
                      <div
                        className="dashboard-progress-fill dashboard-progress-purple"
                        style={{ width: `${Math.min(100, item.percent)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}

          {/* File Metadata Card */}
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <h2 className="dashboard-card-title">Dataset Information</h2>
            </div>
            <div className="dashboard-metadata-list">
              {dataset.fileInfo.metadata.map((item) => (
                <div className="dashboard-metadata-row" key={item.label}>
                  <span className="dashboard-metadata-label">{item.label}</span>
                  {item.isStatus ? (
                    <span className="dashboard-metadata-status">{item.value}</span>
                  ) : (
                    <span className="dashboard-metadata-value" title={item.value}>
                      {item.value}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default DashboardView;
