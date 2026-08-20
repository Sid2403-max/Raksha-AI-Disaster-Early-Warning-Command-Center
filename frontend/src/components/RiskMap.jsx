import { useEffect, useRef, useCallback } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './RiskMap.css'

const RISK_CONFIG = {
  CRITICAL: { color: '#ef4444', glow: 'rgba(239, 68, 68, 0.4)', radius: 22 },
  HIGH:     { color: '#f97316', glow: 'rgba(249, 115, 22, 0.35)', radius: 18 },
  MODERATE: { color: '#f59e0b', glow: 'rgba(245, 158, 11, 0.3)', radius: 15 },
  LOW:      { color: '#10b981', glow: 'rgba(16, 185, 129, 0.25)', radius: 12 },
}

const SOURCE_ICONS = {
  official:     '⚠',
  crowdsourced: '📸',
}

function createRiskMarker(zone) {
  const cfg = RISK_CONFIG[zone.risk_level] || RISK_CONFIG.LOW
  const isCrowdsourced = zone.source === 'crowdsourced'

  const html = `
    <div class="map-marker risk-${zone.risk_level}${isCrowdsourced ? ' crowdsourced' : ''}">
      <div class="marker-pulse"></div>
      <div class="marker-core">
        <span class="marker-icon">${SOURCE_ICONS[zone.source] || '⚠'}</span>
      </div>
    </div>
  `
  return L.divIcon({
    html,
    className: '',
    iconSize: [cfg.radius * 2, cfg.radius * 2],
    iconAnchor: [cfg.radius, cfg.radius],
    popupAnchor: [0, -cfg.radius - 4],
  })
}

function createShelterMarker() {
  return L.divIcon({
    html: `<div class="shelter-marker">🏕</div>`,
    className: '',
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  })
}

export default function RiskMap({ zones, selectedZone, onSelectZone }) {
  const mapRef = useRef(null)
  const mapInstanceRef = useRef(null)
  const markersRef = useRef({})
  const shelterMarkersRef = useRef([])
  const sheltersShownRef = useRef(false)

  // Initialize map once
  useEffect(() => {
    if (mapInstanceRef.current) return

    const map = L.map(mapRef.current, {
      center: [22.5, 82.0],
      zoom: 5,
      zoomControl: false,
      attributionControl: true,
    })

    // Dark tile layer — CartoDB Dark Matter (free)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors © <a href="https://carto.com/">CARTO</a>',
      subdomains: 'abcd',
      maxZoom: 19,
    }).addTo(map)

    // Custom zoom controls
    L.control.zoom({ position: 'bottomright' }).addTo(map)

    mapInstanceRef.current = map

    // Fetch and draw shelters on first load
    fetch('http://localhost:8000/api/shelters')
      .then(r => r.json())
      .then(data => {
        if (sheltersShownRef.current) return
        sheltersShownRef.current = true
        data.shelters.forEach(s => {
          const m = L.marker([s.lat, s.lon], { icon: createShelterMarker() })
            .bindPopup(`
              <div style="min-width:180px">
                <div style="font-weight:600;font-size:13px;margin-bottom:4px">${s.name}</div>
                <div style="font-size:11px;color:#94a3b8">${s.district}, ${s.state}</div>
                <div style="margin-top:8px;font-size:12px">
                  <span style="color:#10b981">Capacity: ${s.capacity}</span> &nbsp;
                  <span style="color:#94a3b8">|</span> &nbsp;
                  <span style="color:#f59e0b">Occupancy: ${s.current_occupancy}</span>
                </div>
                <div style="font-size:11px;color:#94a3b8;margin-top:4px">📞 ${s.contact}</div>
              </div>
            `)
            .addTo(map)
          shelterMarkersRef.current.push(m)
        })
      })
      .catch(() => {})

    return () => {
      map.remove()
      mapInstanceRef.current = null
    }
  }, [])

  // Sync zone markers
  useEffect(() => {
    const map = mapInstanceRef.current
    if (!map) return

    const currentIds = new Set(zones.map(z => z.id))

    // Remove stale markers
    Object.keys(markersRef.current).forEach(id => {
      if (!currentIds.has(id)) {
        markersRef.current[id].remove()
        delete markersRef.current[id]
      }
    })

    // Add/update markers
    zones.forEach(zone => {
      const existing = markersRef.current[zone.id]
      if (existing) {
        existing.setIcon(createRiskMarker(zone))
        return
      }

      const marker = L.marker([zone.lat, zone.lon], {
        icon: createRiskMarker(zone),
        zIndexOffset: zone.risk_level === 'CRITICAL' ? 1000 : 0,
      })

      marker.bindPopup(`
        <div style="min-width:200px">
          <div style="font-size:11px;font-family:monospace;color:${RISK_CONFIG[zone.risk_level]?.color};margin-bottom:6px;letter-spacing:0.1em">${zone.risk_level}</div>
          <div style="font-weight:600;font-size:14px;margin-bottom:2px">${zone.name}</div>
          <div style="font-size:11px;color:#94a3b8;margin-bottom:10px">${zone.district}, ${zone.state}</div>
          <div style="font-size:12px;color:#e2e8f0;line-height:1.5">${zone.brief_en?.substring(0, 120)}...</div>
          <div style="margin-top:10px">
            <button onclick="window.rakshaSelectZone('${zone.id}')"
              style="background:rgba(0,212,255,0.15);border:1px solid rgba(0,212,255,0.3);color:#00d4ff;padding:5px 12px;border-radius:6px;font-size:11px;cursor:pointer;width:100%">
              View Full Brief →
            </button>
          </div>
        </div>
      `)

      marker.on('click', () => onSelectZone(zone))
      marker.addTo(map)
      markersRef.current[zone.id] = marker
    })
  }, [zones, onSelectZone])

  // Expose zone select to popup button
  useEffect(() => {
    window.rakshaSelectZone = (id) => {
      const zone = zones.find(z => z.id === id)
      if (zone) onSelectZone(zone)
    }
    return () => { delete window.rakshaSelectZone }
  }, [zones, onSelectZone])

  // Pan to selected zone
  useEffect(() => {
    const map = mapInstanceRef.current
    if (!map || !selectedZone) return
    map.flyTo([selectedZone.lat, selectedZone.lon], Math.max(map.getZoom(), 8), {
      duration: 1.2,
    })
    markersRef.current[selectedZone.id]?.openPopup()
  }, [selectedZone])

  return (
    <div className="risk-map-wrapper">
      <div ref={mapRef} className="risk-map" />
      <MapLegend />
    </div>
  )
}

function MapLegend() {
  return (
    <div className="map-legend">
      <div className="legend-title">RISK LEVEL</div>
      {Object.entries(RISK_CONFIG).map(([level, cfg]) => (
        <div key={level} className="legend-item">
          <span className="legend-dot" style={{ background: cfg.color, boxShadow: `0 0 6px ${cfg.glow}` }} />
          <span className="legend-label">{level}</span>
        </div>
      ))}
      <div className="legend-divider" />
      <div className="legend-item">
        <span className="legend-icon">🏕</span>
        <span className="legend-label">Shelter</span>
      </div>
      <div className="legend-item">
        <span className="legend-icon">📸</span>
        <span className="legend-label">Field Report</span>
      </div>
    </div>
  )
}
