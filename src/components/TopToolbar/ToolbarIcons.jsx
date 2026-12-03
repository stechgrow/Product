import React from 'react';

export const BackIcon = ({ width = 30, height = 20 }) => (
  <svg
    width={width}
    height={height}
    viewBox="0 0 30 20"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon"
  >
    <path
      d="M28.59 10H1.41"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path
      d="M8.5 3L1.41 10L8.5 17"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

export const UploadIcon = ({ size = 22 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon"
  >
    <path
      d="M21 15V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V15"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <polyline
      points="17 8 12 3 7 8"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <line
      x1="12"
      y1="3"
      x2="12"
      y2="15"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

export const SearchIcon = ({ size = 22 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon toolbar-search-icon"
  >
    <circle
      cx="11"
      cy="11"
      r="7"
      stroke="currentColor"
      strokeWidth="2.2"
    />
    <line
      x1="21"
      y1="21"
      x2="16.65"
      y2="16.65"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
    />
  </svg>
);

export const AIIcon = ({ size = 25 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon"
  >
    {/* Circular chat/AI outline with open top-right arc */}
    <path
      d="M12 4.5C7.85786 4.5 4.5 7.85786 4.5 12C4.5 13.5276 4.95674 14.9486 5.74108 16.1342L5 19.25L8.24803 18.5159C9.37677 19.1424 10.6486 19.5 12 19.5C16.1421 19.5 19.5 16.1421 19.5 12"
      stroke="#FFFFFF"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    {/* Small four-point sparkle / plus accent at top-right */}
    <path
      d="M17.5 3.5V8.5M15 6H20"
      stroke="#FFFFFF"
      strokeWidth="1.9"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

export const RefreshIcon = ({ size = 22 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon"
  >
    {/* Counter-clockwise circular arrow pointing top-left (~10-11 o'clock) */}
    <path
      d="M6.2 8.2C7.55 6.25 9.8 5 12.35 5C16.49 5 19.85 8.36 19.85 12.5C19.85 16.64 16.49 20 12.35 20C8.48 20 5.3 17.07 4.9 13.3"
      stroke="var(--stechgrow-icon-soft)"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path
      d="M5.2 5.2V8.8H8.8"
      stroke="var(--stechgrow-icon-soft)"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);

export const NotificationIcon = ({ size = 22 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className="toolbar-icon"
  >
    {/* Narrower bell silhouette with straighter sides and flat horizontal bottom bar */}
    <path
      d="M17 9.5C17 6.73858 14.7614 4.5 12 4.5C9.23858 4.5 7 6.73858 7 9.5V14.5L5.5 16.75H18.5L17 14.5V9.5Z"
      stroke="var(--stechgrow-icon-soft)"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <path
      d="M10.25 19.25C10.65 19.95 11.28 20.35 12 20.35C12.72 20.35 13.35 19.95 13.75 19.25"
      stroke="var(--stechgrow-icon-soft)"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
