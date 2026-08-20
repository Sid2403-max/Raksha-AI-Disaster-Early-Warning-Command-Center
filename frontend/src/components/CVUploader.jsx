import { useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import './CVUploader.css'

const API = 'http://localhost:8000'

const SEVERITY_COLORS = ['#10b981','#10b981','#84cc16','#84cc16','#f59e0b','#f59e0b','#f97316','#f97316','#ef4444','#ef4444','#dc2626']

export default function CVUploader({ onResult }) {
  const [preview, setPreview] = useState(null)
  const [file, setFile] = useState(null)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [progress, setProgress] = useState(0)
  const [location, setLocation] = useState({ lat: '', lon: '', hint: '' })

  const onDrop = useCallback((accepted) => {
    const f = accepted[0]
    if (!f) return
    setFile(f)
    setResult(null)
    setError(null)
    const reader = new FileReader()
    reader.onload = e => setPreview(e.target.result)
    reader.readAsDataURL(f)
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'image/*': ['.jpg', '.jpeg', '.png', '.webp'] },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  })

  const handleSubmit = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    setProgress(0)

    // Simulate progress for UX
    const tick = setInterval(() => setProgress(p => Math.min(p + 8, 88)), 200)

    const form = new FormData()
    form.append('file', file)
    form.append('lat', location.lat || '20.5937')
    form.append('lon', location.lon || '78.9629')
    form.append('location_hint', location.hint || 'Field Report')

    try {
      const r = await fetch(`${API}/api/cv-assess`, { method: 'POST', body: form })
      if (!r.ok) throw new Error(`Server error: ${r.status}`)
      const data = await r.json()
      clearInterval(tick)
      setProgress(100)
      setResult(data)
      if (onResult) onResult(data)
    } catch (e) {
      clearInterval(tick)
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    setPreview(null)
    setFile(null)
    setResult(null)
    setError(null)
    setProgress(0)
  }

  const sev = result?.assessment?.severity ?? 0
  const sevColor = SEVERITY_COLORS[Math.round(sev)] || '#10b981'
  const sevDeg = (sev / 10) * 270

  return (
    <div className="cv-uploader">
      <div className="cv-header">
        <span className="cv-title">Field Damage Reporter</span>
        <span className="cv-subtitle">AI-powered severity assessment</span>
      </div>

      {!preview ? (
        <div
          {...getRootProps()}
          className={`cv-dropzone${isDragActive ? ' active' : ''}`}
        >
          <input {...getInputProps()} />
          <div className="dropzone-content">
            <div className="dropzone-icon">📸</div>
            <p className="dropzone-text">
              {isDragActive ? 'Drop the photo here' : 'Drop a field photo'}
            </p>
            <p className="dropzone-hint">JPG / PNG / WebP · Max 10 MB</p>
          </div>
        </div>
      ) : (
        <div className="cv-preview-area">
          <img src={preview} className="cv-preview-img" alt="Field photo preview" />
          {!result && (
            <button className="cv-remove-btn" onClick={handleReset} title="Remove">✕</button>
          )}
        </div>
      )}

      {preview && !result && (
        <div className="cv-location-inputs">
          <input
            className="cv-input"
            placeholder="Location name (optional)"
            value={location.hint}
            onChange={e => setLocation(p => ({ ...p, hint: e.target.value }))}
          />
          <div className="cv-coords-row">
            <input
              className="cv-input"
              placeholder="Latitude"
              value={location.lat}
              onChange={e => setLocation(p => ({ ...p, lat: e.target.value }))}
            />
            <input
              className="cv-input"
              placeholder="Longitude"
              value={location.lon}
              onChange={e => setLocation(p => ({ ...p, lon: e.target.value }))}
            />
          </div>
        </div>
      )}

      {loading && (
        <div className="cv-progress-area">
          <div className="cv-progress-bar">
            <div className="cv-progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <p className="cv-progress-label">
            {progress < 40 ? 'Uploading image...' :
             progress < 80 ? 'Gemini Vision analyzing...' :
             'Generating assessment...'}
          </p>
        </div>
      )}

      {error && (
        <div className="cv-error">⚠ {error}</div>
      )}

      {result && result.assessment && (
        <div className="cv-result" style={{ '--sev-color': sevColor }}>
          <div className="result-gauge-area">
            {/* Circular severity gauge */}
            <div className="severity-gauge" style={{ '--deg': `${sevDeg}deg` }}>
              <div className="gauge-track" />
              <div className="gauge-fill" style={{ '--color': sevColor }} />
              <div className="gauge-center">
                <span className="gauge-value" style={{ color: sevColor }}>
                  {sev.toFixed(1)}
                </span>
                <span className="gauge-max">/10</span>
              </div>
            </div>

            <div className="result-meta">
              <div className={`risk-badge ${result.severity_label}`}>
                {result.severity_label}
              </div>
              <div className="result-type">
                {result.assessment.damage_type?.replace('_', ' ')}
              </div>
              {result.assessment.flood_depth_estimate !== 'N/A' && (
                <div className="result-depth">
                  Depth: <strong>{result.assessment.flood_depth_estimate}</strong>
                </div>
              )}
              <div className="result-confidence">
                Confidence: {(result.assessment.confidence * 100).toFixed(0)}%
              </div>
            </div>
          </div>

          <p className="result-description">{result.assessment.description}</p>

          <div className="result-actions">
            <div className="actions-title">Recommended Actions</div>
            {result.assessment.recommended_actions?.map((a, i) => (
              <div key={i} className="action-item">
                <span className="action-num">{i + 1}</span>
                <span>{a}</span>
              </div>
            ))}
          </div>

          {result.assessment.evacuation_needed && (
            <div className="evacuation-banner">
              🚨 IMMEDIATE EVACUATION RECOMMENDED
            </div>
          )}

          <button className="cv-reset-btn" onClick={handleReset}>
            Report Another
          </button>
        </div>
      )}

      {preview && !loading && !result && (
        <button className="cv-submit-btn" onClick={handleSubmit}>
          <span>Assess with Gemini Vision</span>
          <span className="submit-arrow">→</span>
        </button>
      )}
    </div>
  )
}
