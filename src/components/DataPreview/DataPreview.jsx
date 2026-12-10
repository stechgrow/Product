import React, { useState, useEffect, useRef } from 'react';
import { DEFAULT_COLUMNS, DEFAULT_ROWS } from '../../data/sampleDatasets';
import { isCellEmpty } from '../../utils/datasetAnalytics';
import './DataPreview.css';

const PAGE_SIZE = 100;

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

function formatPreviewCell(val) {
  if (isCellEmpty(val)) {
    return { text: '—', isMissing: true };
  }
  if (typeof val === 'boolean') {
    return { text: val ? 'true' : 'false', isMissing: false };
  }
  return { text: String(val), isMissing: false };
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
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const dropdownRef = useRef(null);

  const effectiveTotal = totalRowCount ?? rows.length;
  const isPaginated = isExpanded && rows.length > PAGE_SIZE;
  const totalPages = isPaginated ? Math.ceil(rows.length / PAGE_SIZE) : 1;
  const safePage = Math.min(Math.max(1, currentPage), totalPages);
  const startIndex = isPaginated ? (safePage - 1) * PAGE_SIZE : 0;

  const visibleRows = isExpanded
    ? isPaginated
      ? rows.slice(startIndex, startIndex + PAGE_SIZE)
      : rows
    : rows.slice(0, 9);

  const useFixedColumns = isDefaultDataset && isDefaultColumnSchema(columns);
  const isFiltered = searchQuery.trim().length > 0;
  const needsScroll = isExpanded || !useFixedColumns;

  // Reset pagination when dataset, search, or view mode changes
  useEffect(() => {
    setCurrentPage(1);
  }, [rows, searchQuery, isExpanded]);

  // Close dropdown on outside click or Escape
  useEffect(() => {
    if (!isDropdownOpen) return;

    const handleOutsideClick = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsDropdownOpen(false);
      }
    };
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        setIsDropdownOpen(false);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handleOutsideClick);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [isDropdownOpen]);

  let subtitleText = 'Preview fo your data (first 9 rows)';
  let isDynamicSubtitle = false;
  if (!isDefaultDataset || isFiltered || isExpanded) {
    isDynamicSubtitle = true;
    if (isFiltered) {
      subtitleText = `Showing ${visibleRows.length} of ${rows.length} matching rows (${effectiveTotal.toLocaleString()} total)`;
    } else if (rows.length === 0) {
      subtitleText = 'No data rows available in this dataset';
    } else if (isExpanded) {
      if (isPaginated) {
        const endRow = Math.min(startIndex + PAGE_SIZE, rows.length);
        subtitleText = `Showing rows ${(startIndex + 1).toLocaleString()}–${endRow.toLocaleString()} of ${rows.length.toLocaleString()}`;
      } else {
        subtitleText = `Showing all ${rows.length.toLocaleString()} ${rows.length === 1 ? 'row' : 'rows'}`;
      }
    } else if (rows.length <= 9) {
      subtitleText = `Preview of your data (showing all ${rows.length} ${rows.length === 1 ? 'row' : 'rows'})`;
    } else {
      subtitleText = `Preview of your data (first 9 of ${effectiveTotal.toLocaleString()} rows)`;
    }
  }

  const handleDropdownToggle = () => {
    setIsDropdownOpen((prev) => !prev);
  };

  const handleSelectMode = (expand) => {
    setIsDropdownOpen(false);
    if (onViewAll) {
      onViewAll(expand);
    }
  };

  const buttonLabel = isExpanded ? 'All Rows' : 'View All';

  return (
    <div className="data-preview-card" role="region" aria-label="Data Preview">
      {/* 1. Heading & Subtitle */}
      <h2 className="data-preview-heading">Data Preview</h2>
      <p
        className={`data-preview-subtitle ${isDynamicSubtitle ? 'dynamic' : ''}`}
        title={subtitleText}
      >
        {subtitleText}
      </p>

      {/* 2. View All Dropdown */}
      <div ref={dropdownRef}>
        <button
          type="button"
          className="data-preview-btn-view-all"
          onClick={handleDropdownToggle}
          aria-label={isExpanded ? 'Row View Options: All Rows' : 'View All Data Options'}
          aria-expanded={isDropdownOpen}
          aria-haspopup="menu"
          title={isExpanded ? 'All Rows' : 'View All'}
        >
          <span>{buttonLabel}</span>
          <ChevronDownIcon
            size={14}
            color="currentColor"
            className={`data-preview-chevron ${isDropdownOpen ? 'rotated' : ''}`}
          />
        </button>

        {isDropdownOpen && (
          <div className="data-preview-dropdown-menu" role="menu" aria-label="Preview Row Options">
            <button
              type="button"
              role="menuitemradio"
              aria-checked={!isExpanded}
              className={`data-preview-dropdown-item ${!isExpanded ? 'active' : ''}`}
              onClick={() => handleSelectMode(false)}
            >
              <span>First 9 Rows</span>
              {!isExpanded && <span className="data-preview-dropdown-check">✓</span>}
            </button>
            <button
              type="button"
              role="menuitemradio"
              aria-checked={isExpanded}
              className={`data-preview-dropdown-item ${isExpanded ? 'active' : ''}`}
              onClick={() => handleSelectMode(true)}
            >
              <span>All Rows</span>
              {isExpanded && <span className="data-preview-dropdown-check">✓</span>}
            </button>
          </div>
        )}
      </div>

      {/* 3. Table Container */}
      <div
        className={`data-preview-table-container ${needsScroll ? 'scrollable' : ''} ${isPaginated ? 'paginated' : ''}`}
      >
        <table className={`data-preview-table ${useFixedColumns ? '' : 'dynamic-cols'}`}>
          <thead>
            <tr>
              <th className="col-num" scope="col" aria-label="Row number"></th>
              {columns.map((col, idx) => (
                <th
                  key={`${col}-${idx}`}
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
                <td colSpan={Math.max(1, columns.length + 1)} className="data-preview-empty">
                  {isFiltered ? 'No matching rows found' : 'No data rows available'}
                </td>
              </tr>
            ) : (
              visibleRows.map((row, rowIndex) => (
                <tr key={row.__rowId ?? row.id ?? startIndex + rowIndex}>
                  <td className="col-num">{row.__rowId ?? row.id ?? startIndex + rowIndex + 1}</td>
                  {columns.map((col, idx) => {
                    const cell = formatPreviewCell(row[col]);
                    return (
                      <td
                        key={`${col}-${idx}`}
                        className={`${useFixedColumns ? DEFAULT_COL_CLASSES[idx] : 'col-dynamic'} ${cell.isMissing ? 'cell-missing' : ''}`}
                        title={cell.isMissing ? 'Missing value' : cell.text}
                      >
                        {cell.text}
                      </td>
                    );
                  })}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* 4. Pagination Footer (only rendered in All Rows mode for >100 rows) */}
      {isPaginated && (
        <div className="data-preview-pagination" aria-label="Table pagination">
          <span className="data-preview-pagination-info">
            Page {safePage} of {totalPages}
          </span>
          <div className="data-preview-pagination-controls">
            <button
              type="button"
              className="data-preview-page-btn"
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={safePage <= 1}
            >
              Prev
            </button>
            <button
              type="button"
              className="data-preview-page-btn"
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={safePage >= totalPages}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default DataPreview;
