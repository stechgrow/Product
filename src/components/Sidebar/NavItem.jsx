import React from 'react';

export const NavItem = ({
  icon: Icon,
  label,
  isActive = false,
  onClick,
  gap = 28,
  iconSize,
  iconWidth,
  iconHeight,
  className = ''
}) => {
  return (
    <button
      type="button"
      className={`sidebar-nav-item ${isActive ? 'active' : ''} ${className}`}
      onClick={onClick}
      style={{ '--nav-item-gap': `${gap}px` }}
      title={label}
      aria-label={label}
    >
      <span className="sidebar-nav-item-icon">
        <Icon
          {...(iconWidth ? { width: iconWidth } : {})}
          {...(iconHeight ? { height: iconHeight } : {})}
          {...(iconSize ? { size: iconSize } : {})}
        />
      </span>
      <span className="sidebar-nav-item-label">{label}</span>
    </button>
  );
};

export default NavItem;

