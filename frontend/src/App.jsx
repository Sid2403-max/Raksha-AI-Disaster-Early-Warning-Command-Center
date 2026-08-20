import { useState, useEffect, useCallback, useRef } from 'react'
import MetricsBar from './components/MetricsBar'
import RiskMap from './components/RiskMap'
import AlertFeed from './components/AlertFeed'
import CVUploader from './components/CVUploader'
import RiskBriefPanel from './components/RiskBriefPanel'
import './App.css'

const API = 'http://localhost:8000'
const WS_URL = 'ws://localhost:8000/ws/alerts'

export default function App() {
  const [zones, setZones] = useState([])
  const [alerts, setAlerts] = useState([])
  const [selectedZone, setSelectedZone] = useState(null)
  const [wsStatus, setWsStatus] = useState('connecting')
  const [showCVPanel, setShowCVPanel] = useState(false)
  const [metrics, setMetrics] = useState(null)
  const wsRef = useRef(null)

  // ---------- WebSocket ----------
  useEffect(() => {
    const connect = () => {
      try {
        const ws = new WebSocket(WS_URL)
        wsRef.current = ws

        ws.onopen = () => {
          setWsStatus('connected')
          // Heartbeat
          const ping = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) ws.send('ping')
          }, 20000)
          ws._pingInterval = ping
        }

        ws.onmessage = (e) => {
          const msg = JSON.parse(e.data)
          if (msg.type === 'initial_state') {
            setZones(msg.zones)
            setAlerts([...msg.zones].reverse())
          } else if (msg.type === 'new_zone') {
            setZones(prev => {
              if (prev.find(z => z.id === msg.zone.id)) return prev
              return [...prev, msg.zone]
            })
            setAlerts(prev => [msg.zone, ...prev].slice(0, 50))
          } else if (msg.type === 'update_zone') {
            setZones(prev => prev.map(z => z.id === msg.zone.id ? msg.zone : z))
            if (selectedZone?.id === msg.zone.id) setSelectedZone(msg.zone)
          }
        }

        ws.onclose = () => {
          setWsStatus('reconnecting')
          clearInterval(ws._pingInterval)
          setTimeout(connect, 3000)
        }

        ws.onerror = () => {
          setWsStatus('error')
          ws.close()
        }
      } catch {
        setWsStatus('error')
      }
    }

    connect()
    return () => {
      if (wsRef.current) {
        wsRef.current.onclose = null
        wsRef.current.close()
      }
    }
  }, [])

  // ---------- Metrics ----------
  useEffect(() => {
    const fetchMetrics = () =>
      fetch(`${API}/api/metrics`)
        .then(r => r.json())
        .then(setMetrics)
        .catch(() => {})

    fetchMetrics()
    const interval = setInterval(fetchMetrics, 30000)
    return () => clearInterval(interval)
  }, [zones])

  // ---------- CV upload callback ----------
  const handleCVResult = useCallback((result) => {
    // Zone is already broadcast via WS; just close panel and show a toast-like flash
    setShowCVPanel(false)
  }, [])

  const handleZoneSelect = useCallback((zone) => {
    setSelectedZone(zone)
    setShowCVPanel(false)
  }, [])

  return (
    <div className="app">
      <MetricsBar metrics={metrics} wsStatus={wsStatus} />

      <div className="app-body">
        {/* Map — main content area */}
        <div className="map-area">
          <RiskMap
            zones={zones}
            selectedZone={selectedZone}
            onSelectZone={handleZoneSelect}
          />
        </div>

        {/* Right sidebar */}
        <aside className="sidebar">
          <AlertFeed
            alerts={alerts}
            selectedZone={selectedZone}
            onSelectZone={handleZoneSelect}
          />

          <div className="sidebar-divider" />

          <button
            className="cv-toggle-btn"
            onClick={() => setShowCVPanel(p => !p)}
          >
            <span className="cv-toggle-icon">📸</span>
            {showCVPanel ? 'Close Reporter' : 'Report Field Damage'}
          </button>

          {showCVPanel && (
            <CVUploader onResult={handleCVResult} />
          )}
        </aside>
      </div>

      {/* Slide-up brief panel */}
      {selectedZone && (
        <RiskBriefPanel
          zone={selectedZone}
          onClose={() => setSelectedZone(null)}
        />
      )}
    </div>
  )
}
