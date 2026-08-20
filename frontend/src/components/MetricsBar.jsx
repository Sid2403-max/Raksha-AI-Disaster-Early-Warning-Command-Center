import { useEffect, useState } from 'react'
import './MetricsBar.css'

const RISK_COLORS = {
  CRITICAL: 'var(--color-critical)',
  HIGH: 'var(--color-high)',
  MODERATE: 'var(--color-moderate)',
  LOW: 'var(--color-low)',
}

const WS_LABELS = {
  connected:    { label: 'LIVE', color: '#10b981' },
  connecting:   { label: 'CONNECTING', color: '#f59e0b' },
  reconnecting: { label: 'RECONNECTING', color: '#f97316' },
  error:        { label: 'OFFLINE', color: '#ef4444' },
}

function AnimatedNumber({ value }) {
  const [display, setDisplay] = useState(value)
  useEffect(() => {
    if (value === display) return
    const step = (value - display) / 20
    let current = display
    const id = setInterval(() => {
      current += step
      if (Math.abs(current - value) < Math.abs(step)) {
        setDisplay(value)
        clearInterval(id)
      } else {
        setDisplay(Math.round(current))
      }
    }, 30)
    return () => clearInterval(id)
  }, [value])
  return <span>{display}</span>
}

export default function MetricsBar({ metrics, wsStatus }) {
  const ws = WS_LABELS[wsStatus] || WS_LABELS.connecting

  const m = metrics || {
    active_zones: 5,
    highest_risk_level: 'CRITICAL',
    states_monitored: 5,
    population_at_risk: 246000,
    crowdsourced_reports: 0,
  }

  return (
    <header className="metrics-bar">
      {/* Logo */}
      <div className="brand">
        <div className="brand-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <path d="M12 2L3 7v10l9 5 9-5V7L12 2z" stroke="#00d4ff" strokeWidth="1.5" fill="rgba(0,212,255,0.1)"/>
            <path d="M12 8v4M12 14v.5" stroke="#00d4ff" strokeWidth="2" strokeLinecap="round"/>
          </svg>
        </div>
        <div>
          <div className="brand-name">RAKSHA AI</div>
          <div className="brand-sub">Disaster Intelligence Platform</div>
        </div>
      </div>

      {/* Metrics */}
      <div className="metrics-list">
        <MetricItem
          label="Active Zones"
          value={<AnimatedNumber value={m.active_zones} />}
          color="var(--cyan)"
          icon="⚠"
        />
        <div className="metric-divider" />
        <MetricItem
          label="Highest Alert"
          value={m.highest_risk_level}
          color={RISK_COLORS[m.highest_risk_level] || 'var(--cyan)'}
          icon="🔴"
          mono
        />
        <div className="metric-divider" />
        <MetricItem
          label="States Monitored"
          value={<AnimatedNumber value={m.states_monitored} />}
          color="var(--text-primary)"
          icon="🗺"
        />
        <div className="metric-divider" />
        <MetricItem
          label="Population at Risk"
          value={m.population_at_risk > 0
            ? `${(m.population_at_risk / 1000).toFixed(0)}K`
            : '—'}
          color="var(--color-moderate)"
          icon="👥"
        />
        <div className="metric-divider" />
        <MetricItem
          label="Field Reports"
          value={<AnimatedNumber value={m.crowdsourced_reports || 0} />}
          color="var(--color-low)"
          icon="📸"
        />
      </div>

      {/* Status */}
      <div className="ws-status" style={{ '--ws-color': ws.color }}>
        <span className="ws-dot" />
        <span className="ws-label">{ws.label}</span>
      </div>
    </header>
  )
}

function MetricItem({ label, value, color, icon, mono }) {
  return (
    <div className="metric-item">
      <span className="metric-icon">{icon}</span>
      <div>
        <div className="metric-label">{label}</div>
        <div
          className={`metric-value${mono ? ' mono' : ''}`}
          style={{ color }}
        >
          {value}
        </div>
      </div>
    </div>
  )
}
