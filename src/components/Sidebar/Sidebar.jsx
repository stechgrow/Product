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
    gap: 30
  },
  {
    id: 'exploratory-data-analysis',
    label: 'Exploratory Data Analysis',
    icon: ExploratoryDataAnalysisIcon,
    gap: 30
  },
  {
    id: 'data-analysis',
    label: 'Data Analysis',
    icon: DataAnalysisIcon,
    gap: 30
  },
  {
    id: 'risk-detection-health',
    label: 'Risk Detection & Health',
    icon: RiskDetectionHealthIcon,
    gap: 25
  },
  {
    id: 'advisory-recommendation',
    label: 'Advisory Recommendation',
    icon: AdvisoryRecommendationIcon,
    gap: 28
  },
  {
    id: 'report',
    label: 'Report',
    icon: ReportIcon,
    gap: 28
  },
  {
    id: 'employee-dashboard',
    label: 'Employee Dashboard',
    icon: EmployeeDashboardIcon,
    gap: 25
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
  className = ''
}) => {
  const [internalActiveItem, setInternalActiveItem] = useState('dashboard');
  const [isCollapsed, setIsCollapsed] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const currentActive = controlledActiveItem ?? internalActiveItem;

  const handleItemClick = (id) => {
    setInternalActiveItem(id);
    if (onItemSelect) {
      onItemSelect(id);
    }
  };

  const handleToggleCollapse = () => {
    setIsCollapsed((prev) => !prev);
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
            <StechgrowLogo size={36} />
            <span className="sidebar-brand-title">Stechgrow</span>
          </div>

          <button
            type="button"
            className="sidebar-collapse-button"
            onClick={handleToggleCollapse}
            title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <CollapseIcon size={27} />
          </button>
        </div>

        {/* AI Quick Search Section */}
        <div className="sidebar-search-container">
          <div className="sidebar-search-wrapper">
            <span className="sidebar-search-icon">
              <SearchIcon size={18} />
            </span>
            <input
              type="text"
              className="sidebar-search-input"
              placeholder="AI Quick Search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              aria-label="AI Quick Search"
            />
          </div>
        </div>
      </div>

      {/* Main Navigation Card (Rectangle 106 in Figma: 360 x 828, Radius 20, Fill #1E1E1E) */}
      <div className="sidebar-nav-card">
        {/* Upper Navigation Items */}
        <nav className="sidebar-nav-group sidebar-nav-main" aria-label="Main menu">
          {MAIN_NAV_ITEMS.map((item) => (
            <NavItem
              key={item.id}
              icon={item.icon}
              label={item.label}
              gap={item.gap}
              isActive={currentActive === item.id}
              onClick={() => handleItemClick(item.id)}
            />
          ))}
        </nav>

        {/* Bottom Navigation Items */}
        <nav className="sidebar-nav-group sidebar-nav-bottom" aria-label="Secondary menu">
          {BOTTOM_NAV_ITEMS.map((item) => (
            <NavItem
              key={item.id}
              icon={item.icon}
              label={item.label}
              gap={item.gap}
              isActive={currentActive === item.id}
              onClick={() => handleItemClick(item.id)}
            />
          ))}
        </nav>
      </div>
    </aside>
  );
};

export default Sidebar;
