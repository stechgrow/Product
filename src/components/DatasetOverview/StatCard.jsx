import React from 'react';
import { TrendUpIcon } from './DatasetIcons';

export function StatCard({
  label,
  value,
  supportingText,
  change,
  changeColor = '#00CE55',
  additionalValue,
  additionalValueColor = '#5353F6',
  className = '',
  style,
}) {
  return (
    <div className={`dataset-stat-card ${className}`} style={style}>
      <div className="stat-card-header">
        <div className="stat-card-label">{label}</div>
        <div className="stat-card-horizontal-divider" aria-hidden="true" />
      </div>
      <div className="stat-card-value">{value}</div>
      <div className="stat-card-bottom">
        <span className="stat-card-supporting">{supportingText}</span>
        {change && (
          <span className="stat-card-change" style={{ color: changeColor }}>
            <TrendUpIcon size={12} color={changeColor} />
            <span>{change}</span>
          </span>
        )}
        {additionalValue && (
          <span
            className="stat-card-additional"
            style={{ color: additionalValueColor }}
          >
            {additionalValue}
          </span>
        )}
      </div>
    </div>
  );
}

export default StatCard;
