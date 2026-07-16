import { useEffect, useRef, useState, useCallback } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { colorForFeature, NO_TRANSIT_COLOR } from './colors.js'
import Legend from './Legend.jsx'

const BASEMAP = 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json'
const REDMOND_CENTER = [-122.11, 47.675]
const DEFAULT_ORIGIN = { lat: 47.6097, lon: -122.3331 } // downtown Seattle

function todayStr() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

// Domain (min..max) for the selected metric, from API stats.
function domainFor(stats, metric) {
  if (!stats) return null
  const s = metric === 'ratio' ? stats.ratio : stats.diff_min
  if (s == null || s.min == null || s.max == null) return null
  return { min: s.min, max: s.max }
}

// Attach a color to each feature for the current metric; drop undrawable cells.
function colorize(fc, metric, domain) {
  if (!domain) return { type: 'FeatureCollection', features: [] }
  const feats = []
  for (const f of fc.features) {
    const color = colorForFeature(f.properties, metric, domain)
    if (!color) continue
    feats.push({ ...f, properties: { ...f.properties, __color: color } })
  }
  return { type: 'FeatureCollection', features: feats }
}

export default function App() {
  const mapRef = useRef(null)
  const mapObj = useRef(null)
  const markerRef = useRef(null)
  const dataRef = useRef(null) // last raw FeatureCollection from API

  const [origin, setOrigin] = useState(DEFAULT_ORIGIN)
  const [date, setDate] = useState(todayStr())
  const [time, setTime] = useState('08:00')
  const [cellMeters, setCellMeters] = useState(500)
  const [congestion, setCongestion] = useState(1.0)
  const [metric, setMetric] = useState('ratio')
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState(null)
  const [error, setError] = useState(null)
  const [hover, setHover] = useState(null)

  // --- Map init ---
  useEffect(() => {
    if (mapObj.current) return
    const map = new maplibregl.Map({
      container: mapRef.current,
      style: BASEMAP,
      center: REDMOND_CENTER,
      zoom: 11.5,
    })
    map.addControl(new maplibregl.NavigationControl(), 'top-left')
    mapObj.current = map

    map.on('load', () => {
      map.addSource('grid', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } })
      map.addLayer({
        id: 'grid-fill', type: 'fill', source: 'grid',
        paint: { 'fill-color': ['get', '__color'], 'fill-opacity': 0.62 },
      })
      map.addLayer({
        id: 'grid-line', type: 'line', source: 'grid',
        paint: { 'line-color': '#ffffff', 'line-width': 0.3, 'line-opacity': 0.25 },
      })

      map.on('mousemove', 'grid-fill', (e) => {
        map.getCanvas().style.cursor = 'crosshair'
        const p = e.features[0].properties
        setHover({ x: e.point.x, y: e.point.y, p })
      })
      map.on('mouseleave', 'grid-fill', () => {
        map.getCanvas().style.cursor = ''
        setHover(null)
      })
    })

    map.on('click', (e) => {
      setOrigin({ lat: +e.lngLat.lat.toFixed(5), lon: +e.lngLat.lng.toFixed(5) })
    })

    return () => { map.remove(); mapObj.current = null }
  }, [])

  // --- Origin marker ---
  useEffect(() => {
    const map = mapObj.current
    if (!map) return
    if (!markerRef.current) {
      const el = document.createElement('div')
      el.className = 'origin-marker'
      markerRef.current = new maplibregl.Marker({ element: el, anchor: 'center' })
    }
    markerRef.current.setLngLat([origin.lon, origin.lat]).addTo(map)
  }, [origin])

  // --- Recolor when metric changes (no refetch) ---
  useEffect(() => {
    const map = mapObj.current
    if (!map || !dataRef.current) return
    const src = map.getSource('grid')
    if (src) src.setData(colorize(dataRef.current, metric, domainFor(stats, metric)))
  }, [metric, stats])

  const clear = useCallback(() => {
    dataRef.current = null
    setStats(null)
    setError(null)
    setHover(null)
    const map = mapObj.current
    const src = map && map.getSource('grid')
    if (src) src.setData({ type: 'FeatureCollection', features: [] })
  }, [])

  const compute = useCallback(async () => {
    setLoading(true); setError(null)
    try {
      const res = await fetch('/api/heatmap', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          origin, date, time,
          cell_meters: cellMeters,
          congestion_factor: congestion,
        }),
      })
      if (!res.ok) throw new Error(`API ${res.status}`)
      const fc = await res.json()
      dataRef.current = fc
      const newStats = fc.meta?.stats || null
      setStats(newStats)
      const map = mapObj.current
      const src = map && map.getSource('grid')
      if (src) src.setData(colorize(fc, metric, domainFor(newStats, metric)))
    } catch (err) {
      setError(err.message || 'Request failed')
    } finally {
      setLoading(false)
    }
  }, [origin, date, time, cellMeters, congestion, metric])

  return (
    <div className="app">
      <div ref={mapRef} className="map" />

      <div className="panel">
        <h1>Redmond: Transit vs Driving</h1>
        <p className="sub">Heat map of how much longer transit takes than driving, from your start point.</p>

        <label>Start location <span className="hint">(click the map to move)</span></label>
        <div className="coord">{origin.lat.toFixed(4)}, {origin.lon.toFixed(4)}</div>

        <div className="row">
          <div>
            <label>Date</label>
            <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <label>Depart</label>
            <input type="time" value={time} onChange={(e) => setTime(e.target.value)} />
          </div>
        </div>

        <label>Grid cell size: <b>{cellMeters} m</b>
          <span className="hint"> (smaller = finer & slower)</span></label>
        <div className="res-row">
          <input type="range" min="50" max="1000" step="25" value={Math.min(cellMeters, 1000)}
                 onChange={(e) => setCellMeters(+e.target.value)} />
          <input type="number" className="res-num" min="50" max="2000" step="25" value={cellMeters}
                 onChange={(e) => setCellMeters(Math.max(50, Math.min(2000, +e.target.value || 50)))} />
        </div>
        {cellMeters <= 150 && (
          <div className="warn">Fine grids create thousands of cells — a full poster-resolution run can take a few minutes (results are cached).</div>
        )}

        <label>Driving congestion factor: <b>{congestion.toFixed(2)}×</b>
          <span className="hint"> (free-flow = 1.0)</span></label>
        <input type="range" min="1" max="2.5" step="0.05" value={congestion}
               onChange={(e) => setCongestion(+e.target.value)} />

        <div className="metric-toggle">
          <button className={metric === 'ratio' ? 'on' : ''} onClick={() => setMetric('ratio')}>Ratio (×)</button>
          <button className={metric === 'diff' ? 'on' : ''} onClick={() => setMetric('diff')}>Difference (min)</button>
        </div>

        <div className="actions">
          <button className="compute" onClick={compute} disabled={loading}>
            {loading ? 'Computing…' : 'Compute heat map'}
          </button>
          <button className="clear" onClick={clear} disabled={loading || !stats}>
            Clear
          </button>
        </div>
        {error && <div className="error">{error}</div>}

        {stats && (
          <div className="stats">
            <div><b>{stats.with_data}</b> / {stats.cells} cells reachable</div>
            {metric === 'ratio' ? (
              <div>Transit takes <b>{stats.ratio.p50}×</b> as long (median). Range {stats.ratio.min}–{stats.ratio.max}×.</div>
            ) : (
              <div>Median <b>+{stats.diff_min.p50} min</b> by transit. Range {stats.diff_min.min}–{stats.diff_min.max} min.</div>
            )}
          </div>
        )}

        <Legend metric={metric} domain={domainFor(stats, metric)} noTransitColor={NO_TRANSIT_COLOR} />
        <div className="note">Driving is free-flow (no live traffic). Use the congestion slider for rush hour.</div>
      </div>

      {hover && (
        <div className="tooltip" style={{ left: hover.x + 14, top: hover.y + 14 }}>
          {hover.p.status === 'no_transit' ? (
            <div><b>No transit route</b><br />Drive: {hover.p.drive_min} min</div>
          ) : (
            <>
              <div>Transit: <b>{hover.p.transit_min} min</b></div>
              <div>Drive: <b>{hover.p.drive_min} min</b></div>
              <div>Ratio: <b>{hover.p.ratio}×</b> &nbsp; (+{hover.p.diff_min} min)</div>
            </>
          )}
        </div>
      )}
    </div>
  )
}
