// Color scales for the two heat metrics. The domain (min..max) is supplied by
// the caller and auto-fits the actual data range, so the full green->red ramp
// is always used (red = the biggest ratio / difference in the current map).
// Worse-for-transit = warmer (red). Best = green.

function lerp(a, b, t) {
  return Math.round(a + (b - a) * t)
}

function rgb([r, g, b]) {
  return `rgb(${r},${g},${b})`
}

// Reversed RdYlGn: green (best) -> red (worst).
const RATIO_COLORS = [
  [26, 152, 80], [145, 207, 96], [217, 239, 139],
  [254, 224, 139], [253, 174, 97], [244, 109, 67], [165, 0, 38],
]
const DIFF_COLORS = RATIO_COLORS

function sample(colors, t) {
  t = Math.max(0, Math.min(1, t))
  const x = t * (colors.length - 1)
  const i = Math.floor(x)
  if (i >= colors.length - 1) return rgb(colors[colors.length - 1])
  const f = x - i
  const c0 = colors[i], c1 = colors[i + 1]
  return rgb([lerp(c0[0], c1[0], f), lerp(c0[1], c1[1], f), lerp(c0[2], c1[2], f)])
}

export const NO_TRANSIT_COLOR = 'rgb(118,42,131)' // deep purple: no transit route at all

export const TITLES = { ratio: 'Transit ÷ Driving', diff: 'Transit − Driving' }

// domain: { min, max } for the selected metric (from API stats).
export function colorForFeature(props, metric, domain) {
  if (props.status === 'no_route') return null
  if (props.status === 'no_transit') return NO_TRANSIT_COLOR
  const v = metric === 'ratio' ? props.ratio : props.diff_min
  if (v == null) return null
  const { min, max } = domain
  const t = max > min ? (v - min) / (max - min) : 0.5
  return sample(metric === 'ratio' ? RATIO_COLORS : DIFF_COLORS, t)
}

// n evenly spaced legend stops across the domain.
export function legendStops(metric, domain, n = 6) {
  const colors = metric === 'ratio' ? RATIO_COLORS : DIFF_COLORS
  const { min, max } = domain
  const stops = []
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1)
    const val = min + (max - min) * t
    const label = metric === 'ratio' ? val.toFixed(1) : Math.round(val).toString()
    stops.push({ label, color: sample(colors, t) })
  }
  return stops
}
