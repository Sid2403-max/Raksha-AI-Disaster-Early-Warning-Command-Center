import { useState } from 'react'
import './RiskBriefPanel.css'

const LANG_LABELS = { brief_en: 'EN', brief_hi: 'हिं', brief_mr: 'मर' }

const RISK_COLORS = {
  CRITICAL: 'var(--color-critical)',
  HIGH:     'var(--color-high)',
  MODERATE: 'var(--color-moderate)',
  LOW:      'var(--color-low)',
}

function RiverGauge({ levelPct, river, trend }) {
  if (levelPct == null) return null
  const pct = Math.min(levelPct, 110)
  const color = pct >= 100 ? 'var(--color-critical)' :
                pct >= 85  ? 'var(--color-high)'     :
                pct >= 70  ? 'var(--color-moderate)'  :
                             'var(--color-low)'

  return (
    <div className="river-gauge">
      <div className="gauge-header">
        <span className="gauge-river-name">🌊 {river}</span>
        <span className="gauge-pct mono" style={{ color }}>
          {pct.toFixed(0)}%
          {trend === 'rising' ? ' ↑' : trend === 'falling' ? ' ↓' : ' →'}
        </span>
      </div>
      <div className="gauge-track">
        <div
          className="gauge-fill-bar"
          style={{ width: `${Math.min(pct, 100)}%`, background: color, boxShadow: `0 0 8px ${color}50` }}
        />
        {/* Danger line at 100% */}
        <div className="gauge-danger-line" title="Danger level" />
        {/* Warning line at 85% */}
        <div className="gauge-warning-line" style={{ left: '85%' }} title="Warning level" />
      </div>
      <div className="gauge-labels">
        <span>Normal</span>
        <span style={{ position: 'absolute', left: '85%', transform: 'translateX(-50%)' }}>Warning</span>
        <span>Danger</span>
      </div>
    </div>
  )
}

function WeatherStrip({ weather }) {
  if (!weather || !weather.rain_6h_mm) return null
  return (
    <div className="weather-strip">
      <WeatherTile label="Next 6h" value={`${weather.rain_6h_mm} mm`} icon="🌧" />
      <WeatherTile label="Next 24h" value={`${weather.rain_24h_mm} mm`} icon="⛈" />
      <WeatherTile label="Wind" value={`${weather.max_wind_kmh} km/h`} icon="💨" />
    </div>
  )
}

function WeatherTile({ label, value, icon }) {
  return (
    <div className="weather-tile">
      <span className="weather-icon">{icon}</span>
      <span className="weather-value">{value}</span>
      <span className="weather-label">{label}</span>
    </div>
  )
}

export default function RiskBriefPanel({ zone, onClose }) {
  const [lang, setLang] = useState('brief_en')
  const [refreshing, setRefreshing] = useState(false)

  const color = RISK_COLORS[zone.risk_level] || 'var(--cyan)'
  const brief = zone[lang] || zone.brief_en

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await fetch(`http://localhost:8000/api/risk/${zone.id}/refresh`)
    } catch {}
    finally { setRefreshing(false) }
  }

  return (
    <div className="brief-panel" style={{ '--zone-color': color }}>
      {/* Drag handle / header */}
      <div className="brief-panel-header">
        <div className="brief-panel-drag" />
        <div className="brief-header-content">
          <div className="brief-left">
            <span className={`risk-badge ${zone.risk_level}`}>
              <span className="badge-dot" />
              {zone.risk_level}
            </span>
            {zone.source === 'crowdsourced' && (
              <span className="source-tag">📸 Crowdsourced</span>
            )}
          </div>
          <div className="brief-right">
            <button
              className={`refresh-btn${refreshing ? ' spinning' : ''}`}
              onClick={handleRefresh}
              title="Refresh with Gemini"
            >
              {refreshing ? '⟳' : '↺ Refresh'}
            </button>
            <button className="close-btn" onClick={onClose}>✕</button>
          </div>
        </div>
      </div>

      {/* Zone identity */}
      <div className="brief-identity" style={{ borderLeftColor: color }}>
        <h2 className="brief-zone-name">{zone.name}</h2>
        <p className="brief-zone-location">{zone.district}, {zone.state}</p>
        {zone.population_at_risk && (
          <p className="brief-pop">👥 ~{(zone.population_at_risk / 1000).toFixed(0)}K people at risk</p>
        )}
      </div>

      {/* Content grid */}
      <div className="brief-content">
        {/* Left column */}
        <div className="brief-col-main">
          {/* Language tabs */}
          <div className="lang-tabs">
            {Object.entries(LANG_LABELS).map(([key, label]) => (
              <button
                key={key}
                className={`lang-tab${lang === key ? ' active' : ''}`}
                onClick={() => setLang(key)}
              >
                {label}
              </button>
            ))}
          </div>

          <p className="brief-text">{brief}</p>

          {/* Actions */}
          <div className="actions-section">
            <div className="section-label">WHAT TO DO NOW</div>
            {zone.actions?.map((action, i) => (
              <label key={i} className="action-row">
                <input type="checkbox" className="action-check" />
                <span className="action-text">{action}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Right column */}
        <div className="brief-col-side">
          {/* Severity score */}
          <div className="severity-card">
            <div className="section-label">SEVERITY</div>
            <div className="severity-score" style={{ color }}>
              {zone.severity?.toFixed(1)}
            </div>
            <div className="severity-max">/10</div>
          </div>

          {/* River gauge */}
          {zone.river && (
            <RiverGauge
              levelPct={zone.river_level_pct}
              river={zone.river}
              trend={zone.river_trend}
            />
          )}

          {/* Weather */}
          <WeatherStrip weather={zone.weather} />

          {/* Flood depth if from CV */}
          {zone.flood_depth_estimate && zone.flood_depth_estimate !== 'N/A' && (
            <div className="depth-card">
              <div className="section-label">FIELD REPORT DEPTH</div>
              <div className="depth-value">{zone.flood_depth_estimate}</div>
            </div>
          )}

          {/* Updated at */}
          <div className="update-time">
            Updated: {new Date(zone.updated_at).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })} IST
          </div>
        </div>
      </div>
    </div>
  )
}
