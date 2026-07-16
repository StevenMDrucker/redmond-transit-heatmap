import { legendStops, TITLES } from './colors.js'

export default function Legend({ metric, domain, noTransitColor }) {
  const unit = metric === 'ratio' ? '×' : ' min'
  const stops = domain ? legendStops(metric, domain, 6) : null
  return (
    <div className="legend">
      <div className="legend-title">{TITLES[metric]}{stops ? ` (${unit.trim()})` : ''}</div>
      {stops ? (
        <div className="legend-ramp">
          {stops.map((s, i) => (
            <div key={i} className="legend-cell">
              <span className="swatch" style={{ background: s.color }} />
              <span className="tick">{s.label}</span>
            </div>
          ))}
        </div>
      ) : (
        <div className="legend-empty">Compute a map to see the scale.</div>
      )}
      <div className="legend-cell no-transit">
        <span className="swatch" style={{ background: noTransitColor }} />
        <span className="tick">no transit</span>
      </div>
      {stops && <div className="legend-hint">Scale auto-fits this map's range.</div>}
    </div>
  )
}
