import React, { useState, useRef } from 'react';
import profileGroupAsset from '../../assets/Group 465.png';
import {
  BackIcon,
  UploadIcon,
  SearchIcon,
  AIIcon,
  RefreshIcon,
  NotificationIcon,
} from './ToolbarIcons';
import './TopToolbar.css';

export function TopToolbar({
  onBack,
  onUploadClick,
  onUpload,
  searchQuery: controlledSearchQuery,
  onSearch,
  onSearchSubmit,
  onAIClick,
  onRefresh,
  onNotificationClick,
  onProfileClick,
}) {
  const [internalSearchQuery, setInternalSearchQuery] = useState('');
  const [isRefreshing, setIsRefreshing] = useState(false);
  const fileInputRef = useRef(null);

  const searchQuery = controlledSearchQuery ?? internalSearchQuery;

  const handleBackClick = () => {
    if (onBack) onBack();
    else console.log('TopToolbar: Back button clicked');
  };

  const handleUploadButtonClick = () => {
    if (onUploadClick) {
      onUploadClick();
      return;
    }
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      if (onUpload) onUpload(file);
    }
  };

  const handleSearchChange = (e) => {
    const query = e.target.value;
    if (controlledSearchQuery === undefined) {
      setInternalSearchQuery(query);
    }
    if (onSearch) onSearch(query);
  };

  const handleSearchKeyDown = (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      if (onSearchSubmit) onSearchSubmit(searchQuery);
      else if (onSearch) onSearch(searchQuery);
    } else if (e.key === 'Escape' && searchQuery) {
      e.preventDefault();
      if (controlledSearchQuery === undefined) {
        setInternalSearchQuery('');
      }
      if (onSearch) onSearch('');
    }
  };

  const handleAIClick = () => {
    console.log('TopToolbar: AI button clicked');
    if (onAIClick) onAIClick();
  };

  const handleRefreshClick = () => {
    setIsRefreshing(true);
    setTimeout(() => setIsRefreshing(false), 600);
    if (onRefresh) onRefresh();
  };

  const handleNotificationClick = () => {
    console.log('TopToolbar: Notification button clicked');
    if (onNotificationClick) onNotificationClick();
  };

  const handleProfileClick = () => {
    console.log('TopToolbar: Profile button clicked');
    if (onProfileClick) onProfileClick();
  };

  return (
    <header className="stechgrow-top-toolbar" aria-label="Top Toolbar">
      {/* Hidden file input fallback for Upload button */}
      <input
        type="file"
        ref={fileInputRef}
        accept=".csv,.xlsx,.xls,.json"
        onChange={handleFileChange}
        style={{ display: 'none' }}
        aria-hidden="true"
      />

      {/* Left controls cluster */}
      <div className="toolbar-left-cluster">
        {/* Back Button (86 x 86px) */}
        <button
          type="button"
          className="toolbar-btn-back"
          onClick={handleBackClick}
          aria-label="Go Back"
          title="Back"
        >
          <BackIcon />
        </button>

        {/* Upload Button (170 x 86px) */}
        <button
          type="button"
          className="toolbar-btn-upload"
          onClick={handleUploadButtonClick}
          aria-label="Upload Dataset"
          title="Upload"
        >
          <UploadIcon />
          <span className="toolbar-upload-text">Upload</span>
        </button>

        {/* Search Bar (507 x 86px) */}
        <div className="toolbar-search-wrapper" role="search">
          <SearchIcon />
          <input
            type="text"
            className="toolbar-search-input"
            placeholder="Search for anything"
            value={searchQuery}
            onChange={handleSearchChange}
            onKeyDown={handleSearchKeyDown}
            aria-label="Search for anything"
          />
        </div>
      </div>

      {/* Right controls cluster */}
      <div className="toolbar-right-cluster">
        {/* AI Action Button (86 x 86px, Gradient) */}
        <button
          type="button"
          className="toolbar-btn-ai"
          onClick={handleAIClick}
          aria-label="AI Assistant"
          title="AI Assistant"
        >
          <AIIcon />
        </button>

        {/* Refresh Button (86 x 86px) */}
        <button
          type="button"
          className={`toolbar-btn-refresh ${isRefreshing ? 'spinning' : ''}`}
          onClick={handleRefreshClick}
          aria-label="Refresh Data"
          title="Refresh"
        >
          <RefreshIcon />
        </button>

        {/* Notification Button (86 x 86px) */}
        <button
          type="button"
          className="toolbar-btn-notification"
          onClick={handleNotificationClick}
          aria-label="Notifications"
          title="Notifications"
        >
          <NotificationIcon />
        </button>

        {/* Profile Button (86 x 86px, complete Group 465 asset with border, indicator and shadow) */}
        <button
          type="button"
          className="toolbar-btn-profile"
          onClick={handleProfileClick}
          aria-label="User Profile"
          title="User Profile"
        >
          <img
            src={profileGroupAsset}
            alt="User Avatar"
            className="toolbar-profile-avatar"
            draggable={false}
          />
        </button>
      </div>
    </header>
  );
}

export default TopToolbar;
