import React from 'react';
import { DEFAULT_COLUMNS, DEFAULT_ROWS } from '../../data/sampleDatasets';
import './DataPreview.css';

export const SAMPLE_DATA = DEFAULT_ROWS.map((row) => ({
  id: row.__rowId,
  date: row.Date,
  product: row.Product,
  category: row.Category,
  region: row.Region,
  sales: row.Sales,
  profit: row.Profit,
  unitsSold: row['Units Sold'],
}));

const DEFAULT_COL_CLASSES = [
  'col-date',
  'col-product',
  'col-category',
  'col-region',
  'col-sales',
  'col-profit',
  'col-units',
];

export const ChevronDownIcon = ({ size = 16, color = 'currentColor', className = '' }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 16 16"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
  >
    <path
      d="M4 6L8 10L12 6"
      stroke={color}
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

function isDefaultColumnSchema(columns) {
  return (
    columns.length === DEFAULT_COLUMNS.length &&
    columns.every((col, idx) => col === DEFAULT_COLUMNS[idx])
  );
}

export function DataPreview({
  columns = DEFAULT_COLUMNS,
  rows = DEFAULT_ROWS,
  totalRowCount,
  isExpanded = false,
  searchQuery = '',
  isDefaultDataset = true,
  onViewAll,
}) {
  const effectiveTotal = totalRowCount ?? rows.length;
  const visibleRows = isExpanded ? rows : rows.slice(0, 9);
  const useFixedColumns = isDefaultColumnSchema(columns);
  const isFiltered = searchQuery.trim().length > 0;
  const needsScroll = isExpanded || !useFixedColumns;

  let subtitleText = 'Preview fo your data (first 9 rows)';
  let isDynamicSubtitle = false;
  if (!isDefaultDataset || isFiltered || isExpanded) {
    isDynamicSubtitle = true;
    if (isFiltered) {
      subtitleText = `Showing ${visibleRows.length} of ${rows.length} matching rows (${effectiveTotal} total)`;
    } else if (isExpanded) {
      subtitleText = `Showing all ${visibleRows.length} rows`;
    } else {
      subtitleText = `Preview of your data (first ${Math.min(9, rows.length)} of ${effectiveTotal} rows)`;
    }
  }

  const handleViewAllClick = () => {
    if (onViewAll) onViewAll();
  };

  return (
    <div className="data-preview-card" role="region" aria-label="Data Preview">
      {/* 1. Heading & Subtitle */}
      <h2 className="data-preview-heading">Data Preview</h2>
      <p className={`data-preview-subtitle ${isDynamicSubtitle ? 'dynamic' : ''}`}>
        {subtitleText}
      </p>

      {/* 2. View All Button */}
      <button
        type="button"
        className="data-preview-btn-view-all"
        onClick={handleViewAllClick}
        aria-label={isExpanded ? 'Show First 9 Rows' : 'View All Data'}
        aria-expanded={isExpanded}
        title={isExpanded ? 'Show Less' : 'View All'}
      >
        <span>{isExpanded ? 'Show Less' : 'View All'}</span>
        <ChevronDownIcon
          size={14}
          color="currentColor"
          className={`data-preview-chevron ${isExpanded ? 'rotated' : ''}`}
        />
      </button>

      {/* 3. Table Container */}
      <div className={`data-preview-table-container ${needsScroll ? 'scrollable' : ''}`}>
        <table className={`data-preview-table ${useFixedColumns ? '' : 'dynamic-cols'}`}>
          <thead>
            <tr>
              <th className="col-num" scope="col" aria-label="Row number"></th>
              {columns.map((col, idx) => (
                <th
                  key={col}
                  className={useFixedColumns ? DEFAULT_COL_CLASSES[idx] : 'col-dynamic'}
                  scope="col"
                  title={col}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {visibleRows.length === 0 ? (
              <tr>
                <td colSpan={columns.length + 1} className="data-preview-empty">
                  No matching rows found
                </td>
              </tr>
            ) : (
              visibleRows.map((row, rowIndex) => (
                <tr key={row.__rowId ?? row.id ?? rowIndex}>
                  <td className="col-num">{row.__rowId ?? row.id ?? rowIndex + 1}</td>
                  {columns.map((col, idx) => {
                    const cellVal = row[col] ?? '';
                    return (
                      <td
                        key={col}
                        className={useFixedColumns ? DEFAULT_COL_CLASSES[idx] : 'col-dynamic'}
                        title={String(cellVal)}
                      >
                        {cellVal}
                      </td>
                    );
                  })}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default DataPreview;
