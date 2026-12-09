import { LEVELS, levelOf } from '../../lib/risk'
import { layerValue } from '../../lib/layers'

const BALL = 48
const GAP = 4
const LABEL_H = 22
const LEVEL_COLOR = { bajo: '#8FD8E6', moderado: '#F2D27C', alto: '#F09A6E' }
const NEUTRAL = 'radial-gradient(circle at 35% 30%, #FFFFFF, #E4F4FC 45%, #A9D8F2)'
const SIDES = ['below', 'above', 'right', 'left']

export const shortName = (name) => name.split(' (')[0]
const labelWidth = (name) => Math.round(shortName(name).length * 7.4 + 18)

function labelRect(p, w, side) {
  const r = BALL / 2
  if (side === 'below') return { x: p.x - w / 2, y: p.y + r + GAP, w, h: LABEL_H }
  if (side === 'above') return { x: p.x - w / 2, y: p.y - r - GAP - LABEL_H, w, h: LABEL_H }
  if (side === 'right') return { x: p.x + r + GAP, y: p.y - LABEL_H / 2, w, h: LABEL_H }
  return { x: p.x - r - GAP - w, y: p.y - LABEL_H / 2, w, h: LABEL_H }
}

const overlap = (a, b) =>
  Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y))

function blocked(rect, size) {
  const inside = overlap(rect, { x: 0, y: 0, w: size.w, h: size.h })
  const compass = { x: size.w - 124, y: size.h - 148, w: 124, h: 148 }
  const zoomStack = { x: size.w - 58, y: 60, w: 58, h: 178 }
  return (rect.w * rect.h - inside) * 4 + (overlap(rect, compass) + overlap(rect, zoomStack)) * 2
}

function placeLabels(points, order, size) {
  const balls = points.map(({ id, p }) => ({ id, rect: { x: p.x - BALL / 2, y: p.y - BALL / 2, w: BALL, h: BALL } }))
  const placed = []
  const sides = {}
  for (const id of order) {
    const { p, w } = points.find((pt) => pt.id === id)
    let best = SIDES[0]
    let bestCost = Infinity
    for (const side of SIDES) {
      const rect = labelRect(p, w, side)
      const cost =
        balls.filter((b) => b.id !== id).reduce((s, b) => s + overlap(rect, b.rect), 0) +
        placed.reduce((s, r) => s + overlap(rect, r), 0) +
        blocked(rect, size)
      if (cost < bestCost) {
        best = side
        bestCost = cost
      }
      if (cost === 0) break
    }
    sides[id] = best
    placed.push(labelRect(p, w, best))
  }
  return sides
}

export function layoutLabels(points, size, selectedId) {
  const pts = points.map(({ zone, x, y }) => ({ id: zone.id, p: { x: (x / 100) * size.w, y: (y / 100) * size.h }, w: labelWidth(zone.name) }))
  const ids = pts.map((p) => p.id)
  const order = ids.includes(selectedId) ? [selectedId, ...ids.filter((id) => id !== selectedId)] : ids
  const sides = placeLabels(pts, order, size)
  const rects = pts.flatMap(({ id, p, w }) => [
    { x: p.x - BALL / 2, y: p.y - BALL / 2, w: BALL, h: BALL },
    labelRect(p, w, sides[id])
  ])
  return { sides, rects }
}

export default function ZoneMarkers({ points, sides, layer, selectedId, onSelect, onHover }) {
  return points.map(({ zone, x, y }) => {
    const levelKey = levelOf(zone.score)
    const isRisk = layer === 'riesgo'
    const selected = zone.id === selectedId
    const background = isRisk ? `radial-gradient(circle at 35% 30%, #FFFFFF, ${LEVEL_COLOR[levelKey]} 62%)` : NEUTRAL
    const color = isRisk && levelKey === 'alto' ? '#FFFFFF' : '#12406A'
    return (
      <button
        key={zone.id}
        type="button"
        className={selected ? 'zone-pin is-sel' : 'zone-pin'}
        style={{ left: `${x}%`, top: `${y}%` }}
        aria-label={`${zone.name}, índice ${zone.score}, riesgo ${LEVELS[levelKey].label}`}
        aria-pressed={selected}
        onClick={() => onSelect(zone.id)}
        onMouseEnter={() => onHover(zone.id)}
        onMouseLeave={() => onHover(null)}
        onFocus={() => onHover(zone.id)}
        onBlur={() => onHover(null)}
      >
        <span className={`zone-marker lbl-${sides[zone.id] || 'below'}${selected ? ' is-sel' : ''}`}>
          <span className="zone-ball" style={{ background, color }}>{layerValue(layer, zone)}</span>
          <span className="zone-label">{shortName(zone.name)}</span>
        </span>
      </button>
    )
  })
}
