import React from 'react';
import clipboardIcon from '../../assets/clipboard [Neaticons].svg';

export const ClipboardFileIcon = ({ size = 31.69 }) => (
  <img
    src={clipboardIcon}
    alt=""
    width={size}
    height={size}
    style={{ display: 'block', objectFit: 'contain' }}
    draggable={false}
  />
);

export const ShareIcon = ({ size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <circle cx="18" cy="5" r="3" stroke="currentColor" strokeWidth="2.2" />
    <circle cx="6" cy="12" r="3" stroke="currentColor" strokeWidth="2.2" />
    <circle cx="18" cy="19" r="3" stroke="currentColor" strokeWidth="2.2" />
    <line
      x1="8.59"
      y1="13.51"
      x2="15.42"
      y2="17.49"
      stroke="currentColor"
      strokeWidth="2.2"
    />
    <line
      x1="15.41"
      y1="6.51"
      x2="8.59"
      y2="10.49"
      stroke="currentColor"
      strokeWidth="2.2"
    />
  </svg>
);

export const DownloadIcon = ({ size = 24.2 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path
      d="M21 15V19C21 19.5304 20.7893 20.0391 20.4142 20.4142C20.0391 20.7893 19.5304 21 19 21H5C4.46957 21 3.96086 20.7893 3.58579 20.4142C3.21071 20.0391 3 19.5304 3 19V15"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <polyline
      points="7 10 12 15 17 10"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <line
      x1="12"
      y1="15"
      x2="12"
      y2="3"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
    />
  </svg>
);

export const MoreMenuIcon = ({ size = 24 }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <line
      x1="15"
      y1="6"
      x2="21"
      y2="6"
      stroke="currentColor"
      strokeOpacity="0.48"
      strokeWidth="1.8"
      strokeLinecap="round"
    />
    <line
      x1="3"
      y1="12"
      x2="21"
      y2="12"
      stroke="currentColor"
      strokeOpacity="0.48"
      strokeWidth="1.8"
      strokeLinecap="round"
    />
    <line
      x1="11"
      y1="18"
      x2="21"
      y2="18"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="round"
    />
  </svg>
);

export const TrendUpIcon = ({ size = 14, color = '#00CE55' }) => (
  <svg
    width={size}
    height={size}
    viewBox="0 0 14 14"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
  >
    <path
      d="M7 11.5V2.5"
      stroke={color}
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
    <polyline
      points="3.5 6 7 2.5 10.5 6"
      stroke={color}
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  </svg>
);
