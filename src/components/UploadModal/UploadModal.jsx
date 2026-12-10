import React, { useState, useRef, useEffect } from 'react';
import { SAMPLE_DATASET_OPTIONS } from '../../data/sampleDatasets';
import { inspectDatasetFile } from '../../utils/datasetParser';
import './UploadModal.css';

export function UploadModal({ isOpen, onClose, onDatasetLoaded }) {
  const [isDragging, setIsDragging] = useState(false);
  const [isParsing, setIsParsing] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const [pendingWorkbook, setPendingWorkbook] = useState(null);
  const fileInputRef = useRef(null);
  const dragDepthRef = useRef(0);

  useEffect(() => {
    if (!isOpen) {
      setIsDragging(false);
      setIsParsing(false);
      setErrorMsg('');
      setPendingWorkbook(null);
      dragDepthRef.current = 0;
      return;
    }

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const processFile = async (file) => {
    if (!file) return;
    setErrorMsg('');
    setPendingWorkbook(null);
    setIsParsing(true);
    try {
      // Allow parsing indicator to render before synchronous workbook decoding
      await new Promise((resolve) => setTimeout(resolve, 0));
      const inspected = await inspectDatasetFile(file);
      if (inspected.needsSheetSelection) {
        setPendingWorkbook(inspected);
      } else {
        const dataset = inspected.buildDataset();
        onDatasetLoaded(dataset);
        onClose();
      }
    } catch (err) {
      setErrorMsg(err?.message || 'Unable to parse the selected file.');
    } finally {
      setIsParsing(false);
    }
  };

  const handleWorksheetSelect = (sheetName) => {
    if (!pendingWorkbook) return;
    setErrorMsg('');
    try {
      const dataset = pendingWorkbook.buildDataset({ sheetName });
      onDatasetLoaded(dataset);
      onClose();
    } catch (err) {
      setErrorMsg(err?.message || 'Unable to read the selected worksheet.');
    }
  };

  const handleBrowseClick = () => {
    setErrorMsg('');
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
      fileInputRef.current.click();
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  const handleDragEnter = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current += 1;
    setIsDragging(true);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isDragging) setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current = Math.max(0, dragDepthRef.current - 1);
    if (dragDepthRef.current === 0) {
      setIsDragging(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    dragDepthRef.current = 0;
    setIsDragging(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) {
      processFile(file);
    }
  };

  const handleSampleClick = (option) => {
    setErrorMsg('');
    setPendingWorkbook(null);
    const dataset = option.createDataset();
    onDatasetLoaded(dataset);
    onClose();
  };

  return (
    <div
      className="upload-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="upload-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="upload-modal-card">
        <div className="upload-modal-header">
          <div>
            <h2 id="upload-modal-title" className="upload-modal-title">
              Upload Dataset
            </h2>
            <p className="upload-modal-subtitle">
              Import CSV or Excel (.xlsx, .xls) files to analyze in Stechgrow
            </p>
          </div>
          <button
            type="button"
            className="upload-modal-close"
            onClick={onClose}
            aria-label="Close Upload Modal"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path
                d="M18 6L6 18M6 6L18 18"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>

        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls,.json"
          onChange={handleFileChange}
          style={{ display: 'none' }}
          aria-hidden="true"
        />

        <div
          className={`upload-dropzone ${isDragging ? 'dragging' : ''}`}
          onDragEnter={handleDragEnter}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <div className="upload-dropzone-icon" aria-hidden="true">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
              <path
                d="M21 15V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V15"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <polyline
                points="17 8 12 3 7 8"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <line
                x1="12"
                y1="3"
                x2="12"
                y2="15"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
          <p className="upload-dropzone-primary">
            {isParsing
              ? 'Parsing dataset...'
              : isDragging
                ? 'Drop your file here'
                : 'Drag and drop your dataset file here'}
          </p>
          <p className="upload-dropzone-secondary">
            Supported formats: .csv, .xlsx, .xls
          </p>
          <button
            type="button"
            className="upload-browse-btn"
            onClick={handleBrowseClick}
            disabled={isParsing}
          >
            {isParsing ? 'Processing...' : 'Browse Files'}
          </button>
        </div>

        {errorMsg && (
          <div className="upload-modal-error" role="alert">
            {errorMsg}
          </div>
        )}

        {pendingWorkbook ? (
          <div className="upload-samples-section">
            <div className="upload-sheets-header">
              <div className="upload-samples-heading" style={{ marginBottom: 0 }}>
                Select a worksheet from &ldquo;{pendingWorkbook.fileName}&rdquo;
              </div>
              <button
                type="button"
                className="upload-sheet-cancel"
                onClick={() => setPendingWorkbook(null)}
              >
                Cancel
              </button>
            </div>
            <div className="upload-samples-grid upload-sheets-list">
              {pendingWorkbook.sheets.map((sheet) => (
                <button
                  key={sheet.name}
                  type="button"
                  className="upload-sample-card"
                  disabled={sheet.isEmpty}
                  onClick={() => handleWorksheetSelect(sheet.name)}
                >
                  <div className="upload-sample-top">
                    <span className="upload-sample-title">{sheet.name}</span>
                    <span className="upload-sample-badge">
                      {sheet.isEmpty
                        ? 'Empty'
                        : `${sheet.rowCount.toLocaleString()} rows • ${sheet.colCount} cols`}
                    </span>
                  </div>
                  <span className="upload-sample-desc">
                    {sheet.isEmpty
                      ? 'Worksheet has no data'
                      : sheet.isDefault
                        ? 'First non-empty worksheet (Recommended)'
                        : 'Click to import this worksheet'}
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="upload-samples-section">
            <div className="upload-samples-heading">Or load a sample dataset</div>
            <div className="upload-samples-grid">
              {SAMPLE_DATASET_OPTIONS.map((option) => (
                <button
                  key={option.id}
                  type="button"
                  className="upload-sample-card"
                  onClick={() => handleSampleClick(option)}
                  disabled={isParsing}
                >
                  <div className="upload-sample-top">
                    <span className="upload-sample-title">{option.title}</span>
                    <span className="upload-sample-badge">{option.badge}</span>
                  </div>
                  <span className="upload-sample-desc">{option.description}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default UploadModal;
