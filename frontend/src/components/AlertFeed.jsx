import { useState } from 'react'
import './AlertFeed.css'

const RISK_COLORS = {
  CRITICAL: 'var(--color-critical)',
  HIGH:     'var(--color-high)',
  MODERATE: 'var(--color-moderate)',
  LOW:      'var(--color-low)',
}

function timeAgo(ts) {
  const diff = (Date.now() - new Date(ts)) / 1000
  if (diff < 60) return `${Math.round(diff)}s ago`
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`
  return `${Math.round(diff / 3600)}h ago`
}

function AlertCard({ zone, isSelected, onClick }) {
  const [expanded, setExpanded] = useState(false)
  const color = RISK_COLORS[zone.risk_level] || 'var(--text-primary)'
  const isCrowdsourced = zone.source === 'crowdsourced'

  return (
    <div
      className={`alert-card${isSelected ? ' selected' : ''}`}
      style={{ '--alert-color': color }}
      onClick={onClick}
    >
      <div className="alert-card-header">
        <div className="alert-meta-left">
          <span className={`risk-badge ${zone.risk_level}`}>
            <span className="badge-dot" />
            {zone.risk_level}
          </span>
          {isCrowdsourced && (
            <span className="source-badge crowdsourced">📸 Field</span>
          )}
        </div>
        <span className="alert-time mono">{timeAgo(zone.updated_at)}</span>
      </div>

      <div className="alert-location">
        <span className="alert-name">{zone.name}</span>
        <span className="alert-district">{zone.district && zone.state && `${zone.district}, ${zone.state}`}</span>
      </div>

      <p className="alert-brief">
        {expanded ? zone.brief_en : `${zone.brief_en?.substring(0, 100)}...`}
      </p>

      <div className="alert-card-footer">
        {zone.river && (
          <span className="river-chip">
            🌊 {zone.river} — {zone.river_level_pct?.toFixed(0)}%
          </span>
        )}
        {zone.flood_depth_estimate && zone.flood_depth_estimate !== 'N/A' && (
          <span className="depth-chip">Depth: {zone.flood_depth_estimate}</span>
        )}
        <button
          className="expand-btn"
          onClick={(e) => { e.stopPropagation(); setExpanded(p => !p) }}
        >
          {expanded ? 'Less ↑' : 'More ↓'}
        </button>
      </div>
    </div>
  )
}

export default function AlertFeed({ alerts, selectedZone, onSelectZone }) {
  const [filter, setFilter] = useState('ALL')

  const filtered = alerts.filter(a =>
    filter === 'ALL' || a.risk_level === filter || a.source === filter
  )

  return (
    <div className="alert-feed">
      <div className="feed-header">
        <h2 className="feed-title">
          <span className="feed-dot" />
          LIVE ALERTS
        </h2>
        <span className="alert-count mono">{alerts.length}</span>
      </div>

      <div className="feed-filters">
        {['ALL', 'CRITICAL', 'HIGH', 'MODERATE', 'crowdsourced'].map(f => (
          <button
            key={f}
            className={`filter-btn${filter === f ? ' active' : ''}`}
            onClick={() => setFilter(f)}
          >
            {f === 'crowdsourced' ? '📸' : f}
          </button>
        ))}
      </div>

      <div className="feed-list">
        {filtered.length === 0 ? (
          <div className="feed-empty">No alerts matching filter</div>
        ) : (
          filtered.map(zone => (
            <AlertCard
              key={zone.id}
              zone={zone}
              isSelected={selectedZone?.id === zone.id}
              onClick={() => onSelectZone(zone)}
            />
          ))
        )}
      </div>
    </div>
  )
}
