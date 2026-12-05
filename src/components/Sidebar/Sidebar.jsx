import React, { useState } from 'react';
import './Sidebar.css';
import { NavItem } from './NavItem';
import {
  StechgrowLogo,
  CollapseIcon,
  SearchIcon,
  DashboardIcon,
  ExploratoryDataAnalysisIcon,
  DataAnalysisIcon,
  RiskDetectionHealthIcon,
  AdvisoryRecommendationIcon,
  ReportIcon,
  EmployeeDashboardIcon,
  PreferencesIcon,
  ThemeIcon,
  HelpSupportIcon,
  SettingsIcon
} from './Icons';

const MAIN_NAV_ITEMS = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    icon: DashboardIcon,
    gap: 30,
    iconWidth: 27.05,
    iconHeight: 27.05
  },
  {
    id: 'exploratory-data-analysis',
    label: 'Exploratory Data Analysis',
    icon: ExploratoryDataAnalysisIcon,
    gap: 30,
    iconSize: 24
  },
  {
    id: 'data-analysis',
    label: 'Data Analysis',
    icon: DataAnalysisIcon,
    gap: 30,
    iconSize: 24
  },
  {
    id: 'risk-detection-health',
    label: 'Risk Detection & Health',
    icon: RiskDetectionHealthIcon,
    gap: 25,
    iconWidth: 28,
    iconHeight: 29
  },
  {
    id: 'advisory-recommendation',
    label: 'Advisory Recommendation',
    icon: AdvisoryRecommendationIcon,
    gap: 28,
    iconSize: 24
  },
  {
    id: 'report',
    label: 'Report',
    icon: ReportIcon,
    gap: 28,
    iconSize: 24
  },
  {
    id: 'employee-dashboard',
    label: 'Employee Dashboard',
    icon: EmployeeDashboardIcon,
    gap: 25,
    iconWidth: 27.05,
    iconHeight: 27.05
  }
];

const BOTTOM_NAV_ITEMS = [
  {
    id: 'preferences',
    label: 'Preferences',
    icon: PreferencesIcon,
    gap: 28
  },
  {
    id: 'theme',
    label: 'Theme',
    icon: ThemeIcon,
    gap: 28
  },
  {
    id: 'help-support',
    label: 'Help & Support',
    icon: HelpSupportIcon,
    gap: 28
  },
  {
    id: 'settings',
    label: 'Settings',
    icon: SettingsIcon,
    gap: 28
  }
];

export const Sidebar = ({
  activeItem: controlledActiveItem,
  onItemSelect,
  theme = 'dark',
  className = ''
}) => {
  const [internalActiveItem, setInternalActiveItem] = useState(null);
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const currentActive = controlledActiveItem ?? internalActiveItem;
  const normalizedSearch = searchQuery.trim().toLowerCase();
  const visibleMainItems = normalizedSearch
    ? MAIN_NAV_ITEMS.filter((item) => item.label.toLowerCase().includes(normalizedSearch))
    : MAIN_NAV_ITEMS;
  const visibleBottomItems = normalizedSearch
    ? BOTTOM_NAV_ITEMS.filter((item) => item.label.toLowerCase().includes(normalizedSearch))
    : BOTTOM_NAV_ITEMS;

  const getItemClassName = (id) => {
    if (id === 'risk-detection-health') return 'sidebar-nav-item-risk';
    if (id === 'dashboard') return 'sidebar-nav-item-dashboard';
    if (id === 'employee-dashboard') return 'sidebar-nav-item-employee';
    return '';
  };

  const handleItemClick = (id) => {
    if (id !== 'theme') {
      setInternalActiveItem(id);
    }
    if (onItemSelect) {
      onItemSelect(id);
    }
  };

  const handleToggleCollapse = () => {
    setIsCollapsed((prev) => !prev);
  };

  const handleSearchKeyDown = (e) => {
    if (e.key === 'Enter') {
      const firstMatch = visibleMainItems[0] || visibleBottomItems[0];
      if (firstMatch) {
        handleItemClick(firstMatch.id);
      }
    } else if (e.key === 'Escape' && searchQuery) {
      setSearchQuery('');
    }
  };

  return (
    <aside
      className={`stechgrow-sidebar ${isCollapsed ? 'collapsed' : ''} ${className}`}
      aria-label="Sidebar navigation"
    >
      {/* Top Branding & AI Search Card (Rectangle 107 in Figma: 360 x 192, Radius 20, Fill #1E1E1E) */}
      <div className="sidebar-brand-card">
        {/* Header: Logo + Brand Name + Collapse Icon */}
        <div className="sidebar-brand-header">
          <div className="sidebar-brand-identity">
            <StechgrowLogo size={43.85} width={43.85} height={43.85} />
            <span className="sidebar-brand-title">Stechgrow</span>
          </div>

          <button
            type="button"
            className="sidebar-collapse-button"
            onClick={handleToggleCollapse}
            title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <CollapseIcon size={27.05} width={27.05} height={27.05} />
          </button>
        </div>

        {/* AI Quick Search Section */}
        <div className="sidebar-search-container">
          <div className="sidebar-search-wrapper">
            <span className="sidebar-search-icon">
              <SearchIcon size={22} />
            </span>
            <input
              type="text"
              className="sidebar-search-input"
              placeholder="AI Quick Search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={handleSearchKeyDown}
              aria-label="AI Quick Search"
            />
          </div>
        </div>
      </div>

      {/* Main Navigation Card (Rectangle 106 in Figma: 360 x 828, Radius 20, Fill #1E1E1E) */}
      <div className="sidebar-nav-card">
        {/* Upper Navigation Items */}
        <nav className="sidebar-nav-group sidebar-nav-main" aria-label="Main menu">
          {visibleMainItems.map((item) => (
            <NavItem
              key={item.id}
              icon={item.icon}
              label={item.label}
              gap={item.gap}
              iconWidth={item.iconWidth}
              iconHeight={item.iconHeight}
              iconSize={item.iconSize}
              isActive={currentActive === item.id}
              className={getItemClassName(item.id)}
              title={
                item.id === 'theme'
                  ? theme === 'dark'
                    ? 'Switch to Light Theme'
                    : 'Switch to Dark Theme'
                  : item.label
              }
              ariaPressed={item.id === 'theme' ? theme === 'light' : undefined}
              onClick={() => handleItemClick(item.id)}
            />
          ))}
        </nav>

        {/* Bottom Navigation Items */}
        <nav className="sidebar-nav-group sidebar-nav-bottom" aria-label="Secondary menu">
          {visibleBottomItems.map((item) => (
            <NavItem
              key={item.id}
              icon={item.icon}
              label={item.label}
              gap={item.gap}
              iconWidth={item.iconWidth}
              iconHeight={item.iconHeight}
              iconSize={item.iconSize}
              isActive={currentActive === item.id}
              className={getItemClassName(item.id)}
              title={
                item.id === 'theme'
                  ? theme === 'dark'
                    ? 'Switch to Light Theme'
                    : 'Switch to Dark Theme'
                  : item.label
              }
              ariaPressed={item.id === 'theme' ? theme === 'light' : undefined}
              onClick={() => handleItemClick(item.id)}
            />
          ))}
        </nav>
      </div>
    </aside>
  );
};

export default Sidebar;

