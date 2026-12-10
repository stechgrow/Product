import React from 'react';
import clipboardIcon from '../../assets/clipboard [Neaticons].svg';
import './FileInformation.css';

export const FileDocumentIcon = ({ size = 18 }) => (
  <img
    src={clipboardIcon}
    alt=""
    width={size}
    height={size}
    style={{ display: 'block', objectFit: 'contain' }}
    draggable={false}
  />
);

export const DEFAULT_FILE_DETAILS = {
  filename: 'Stechgorw_Design Team_Monthly Record.exl',
  subtitle: 'Uploaded on 19 Feb 2025, 10:24 AM | 12.4 MB | Excel File',
  metadata: [
    { label: 'File Name', value: 'Sales_Data_2024.xlsx' },
    { label: 'File Type', value: 'Excel (.xlsx)' },
    { label: 'Uploaded', value: '19 Feb 2025, 10:24 AM' },
    { label: 'Uploaded By', value: 'You' },
    { label: 'Data Source', value: 'Manual Upload' },
    { label: 'Status', value: 'Analyzed', isStatus: true },
  ],
};

export function FileInformation({ data = DEFAULT_FILE_DETAILS }) {
  const { filename, subtitle, metadata } = data;
  const hasExtraRows = Array.isArray(metadata) && metadata.length > 6;

  return (
    <div
      className={`file-info-card ${hasExtraRows ? 'has-extra-rows' : ''}`}
      role="region"
      aria-label="File Information"
    >
      {/* 1. Header */}
      <div className="file-info-header">
        <h2 className="file-info-title">File Information</h2>
      </div>

      {/* 2. File Preview Snippet */}
      <div className="file-info-snippet">
        <div className="file-info-snippet-icon" aria-hidden="true">
          <FileDocumentIcon size={18} />
        </div>
        <div className="file-info-snippet-text">
          <div className="file-info-snippet-name" title={filename}>
            {filename}
          </div>
          <div className="file-info-snippet-sub" title={subtitle}>
            {subtitle}
          </div>
        </div>
      </div>

      {/* 3. Metadata Rows */}
      <div className="file-info-metadata-list">
        {metadata.map((item, index) => (
          <div className="file-info-row" key={item.label || index}>
            <span className="file-info-label">{item.label}</span>
            {item.isStatus ? (
              <span className="file-info-status-badge">{item.value}</span>
            ) : (
              <span className="file-info-value" title={item.value}>
                {item.value}
              </span>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

export default FileInformation;
