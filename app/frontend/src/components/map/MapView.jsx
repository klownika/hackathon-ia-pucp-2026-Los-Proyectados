import { useEffect, useMemo, useRef, useState } from 'react'
import Compass from './Compass'
import HeatField from './HeatField'
import SectorTooltip from './SectorTooltip'
import ZoneMarkers, { layoutLabels } from './ZoneMarkers'
import { BasemapSwitch, ScaleTag, ZoomStack } from './MapControls'
import TileLayer from './TileLayer'
import { BASEMAPS, loadBasemap, saveBasemap } from '../../lib/basemaps'
import { makeView } from '../../lib/mapView'
import { cellIndex, gridGeometry } from '../../lib/grid'
import { LAYERS } from '../../lib/layers'
import { peakStep } from '../../lib/risk'
import { stepLabel } from '../../lib/time'
import { GEO_PLACES } from '../../data/places'

const ZOOM_MIN = 1
const ZOOM_MAX = 2.2
const ZOOM_STEP = 0.4
const PLACE_ICON = { peak: '▲', lake: '◆', range: '' }

function useBoxSize(ref) {
  const [size, setSize] = useState({ w: 0, h: 0 })
  useEffect(() => {
    const el = ref.current
    if (!el) return undefined
    const read = () => setSize((s) => (s.w === el.clientWidth && s.h === el.clientHeight ? s : { w: el.clientWidth, h: el.clientHeight }))
    read()
    const ro = new ResizeObserver(read)
    ro.observe(el)
    return () => ro.disconnect()
  }, [ref])
  return size
}

const PIN_GAP = 54

function spreadPins(pins, size) {
  const pts = pins.map((p) => ({ ...p, px: (p.x / 100) * size.w, py: (p.y / 100) * size.h }))
  for (let k = 0; k < 24; k++) {
    let moved = false
    for (let i = 0; i < pts.length; i++) {
      for (let j = i + 1; j < pts.length; j++) {
        const a = pts[i]
        const b = pts[j]
        let dx = b.px - a.px
        let dy = b.py - a.py
        const d = Math.hypot(dx, dy)
        if (d >= PIN_GAP) continue
        if (d < 0.01) {
          dx = 0
          dy = 1
        }
        const push = (PIN_GAP - d) / 2 / Math.max(d, 1)
        a.px -= dx * push
        a.py -= dy * push
        b.px += dx * push
        b.py += dy * push
        moved = true
      }
    }
    if (!moved) break
  }
  return pts.map(({ px, py, ...p }) => ({ ...p, x: (px / size.w) * 100, y: (py / size.h) * 100 }))
}

const visible = (p, margin = 3) => p.x > margin && p.x < 100 - margin && p.y > margin && p.y < 100 - margin

function pickPlaces(candidates, blockers, size) {
  const kept = []
  const hits = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h
  const controls = [
    { x: 0, y: 0, w: size.w - 60, h: 118 },
    { x: size.w - 60, y: 0, w: 60, h: 240 },
    { x: size.w - 124, y: size.h - 150, w: 124, h: 150 },
    { x: 0, y: size.h - 64, w: 300, h: 64 }
  ]
  for (const c of candidates) {
    const w = (c.name.length + (c.note ? c.note.length + 1 : 0)) * 6.5 + 22
    const rect = { x: (c.x / 100) * size.w - w / 2 - 4, y: (c.y / 100) * size.h - 10, w: w + 8, h: 20 }
    if ([...controls, ...blockers, ...kept.map((k) => k.rect)].some((b) => hits(rect, b))) continue
    kept.push({ ...c, rect })
  }
  return kept
}

export default function MapView({ now, series, hours, step, grid, layer, selected, onSelect, showFires, fires, domain }) {
  const stageRef = useRef(null)
  const size = useBoxSize(stageRef)
  const [basemap, setBasemap] = useState(loadBasemap)
  const [opacity, setOpacity] = useState(0.75)
  const [cells, setCells] = useState(false)
  const [places, setPlaces] = useState(true)
  const [zoom, setZoom] = useState(ZOOM_MIN)
  const [hoverId, setHoverId] = useState(null)
  const [readout, setReadout] = useState(null)

  const geometry = useMemo(() => gridGeometry(domain), [domain])
  const heatValues = useMemo(() => grid.cells.map((c) => c.v), [grid])
  const layerInfo = LAYERS.find((l) => l.id === layer)

  const base = BASEMAPS.find((b) => b.id === basemap) || BASEMAPS[0]
  const ready = size.w > 0 && size.h > 0
  const view = useMemo(() => makeView(geometry.bounds, ready ? size : { w: 600, h: 700 }), [geometry, size, ready])
  const toPct = view.toPct
  const zoomed = zoom > ZOOM_MIN
  const focus = toPct(selected.lat, selected.lon)
  const ox = zoomed ? focus.x : 50
  const oy = zoomed ? focus.y : 50
  const project = (lat, lon) => {
    const p = toPct(lat, lon)
    return { x: ox + (p.x - ox) * zoom, y: oy + (p.y - oy) * zoom }
  }

  const pins = spreadPins(
    now.map((zone) => ({ zone, ...project(zone.lat, zone.lon) })).filter((p) => visible(p) || p.zone.id === selected.id),
    ready ? size : { w: 600, h: 700 }
  )
  const boxSize = ready ? size : { w: 600, h: 700 }
  const labels = layoutLabels(pins, boxSize, selected.id)
  const placeList = places
    ? pickPlaces(
        GEO_PLACES.filter((p) => zoom >= (p.minZoom || ZOOM_MIN))
          .map((p) => ({ ...p, ...project(p.lat, p.lon) }))
          .filter((p) => visible(p, 2)),
        labels.rects,
        boxSize
      )
    : []
  const fireList = showFires ? fires.map((f) => project(f.lat, f.lon)).filter((p) => visible(p, 1)) : []
  const hovered = hoverId && pins.find((p) => p.zone.id === hoverId)

  const detailRect = {
    x: (ox / 100) * size.w * (1 - 1 / zoom),
    y: (oy / 100) * size.h * (1 - 1 / zoom),
    w: size.w / zoom,
    h: size.h / zoom
  }

  const changeZoom = (z) => {
    setReadout(null)
    setZoom(z)
  }

  const chooseBasemap = (id) => {
    setBasemap(id)
    saveBasemap(id)
  }

  const read = (e) => {
    const rect = stageRef.current.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top
    const wx = ox + ((x / rect.width) * 100 - ox) / zoom
    const wy = oy + ((y / rect.height) * 100 - oy) / zoom
    const geo = view.fromPct(wx, wy)
    const cell = geometry.locate(geo.lat, geo.lon)
    if (!cell) return setReadout(null)
    const value = grid.cells[cellIndex(grid, cell.rowSouth, cell.col)]
    return setReadout({ x, y, ...cell, raw: value ? value.raw : null })
  }

  const fmt = (raw) => (raw == null ? 'valor ilustrativo (mock)' : `${raw.toFixed(grid.digits)}${grid.unit ? ` ${grid.unit}` : ''}`)
  let readoutClass = 'ice cell-readout'
  if (readout && readout.x > size.w - 200) readoutClass += ' flip-x'
  if (readout && readout.y > size.h - 110) readoutClass += ' flip-y'

  return (
    <section aria-label="Mapa del pronóstico" className={`mapbox rise bm-${basemap}`}>
      <div className="world" style={{ transform: `scale(${zoom})`, transformOrigin: `${ox}% ${oy}%` }}>
        {basemap === 'satelite' && <div className="relief" aria-hidden="true" />}
        {ready && <TileLayer key={basemap} base={base} view={view} zoom={1} rect={{ x: 0, y: 0, w: size.w, h: size.h }} />}
        {ready && zoomed && <TileLayer key={`${basemap}-detail`} base={base} view={view} zoom={zoom} rect={detailRect} className="detail" />}
        <div className="heat-box" style={{ left: `${view.domain.x}%`, top: `${view.domain.y}%`, width: `${view.domain.w}%`, height: `${view.domain.h}%` }}>
          <HeatField values={heatValues} cols={grid.cols} rows={grid.rows} layer={layer} cells={cells} opacity={opacity} />
        </div>
      </div>
      <div className="map-shine" />

      <div ref={stageRef} className="map-stage" onMouseMove={read} onClick={read} onMouseLeave={() => setReadout(null)} />

      {placeList.map((p) => (
        <span key={p.name} className={`place ${p.kind}`} style={{ left: `${p.x}%`, top: `${p.y}%` }} title={`${p.name} · ubicación aproximada`}>
          {PLACE_ICON[p.kind] && <span className="place-icon">{PLACE_ICON[p.kind]}</span>}
          {p.name}
          {p.note && <span className="mono place-note">{p.note}</span>}
        </span>
      ))}

      {fireList.map((p, i) => (
        <span key={i} aria-label="Foco de calor reportado (FIRMS)" className="orb fire" style={{ left: `${p.x}%`, top: `${p.y}%` }} />
      ))}

      <ZoneMarkers points={pins} sides={labels.sides} layer={layer} selectedId={selected.id} onSelect={onSelect} onHover={setHoverId} />

      {hovered && (
        <div
          className="ice tooltip"
          role="tooltip"
          style={{
            left: `${hovered.x}%`,
            top: `${hovered.y}%`,
            transform: `translate(${hovered.x > 55 ? 'calc(-100% - 34px)' : '34px'}, ${hovered.y > 70 ? '-100%' : '-30%'})`
          }}
        >
          <SectorTooltip sector={hovered.zone} peak={peakStep(series, hovered.zone.id)} hours={hours} />
        </div>
      )}

      {readout && !hovered && (
        <div className={readoutClass} style={{ left: readout.x, top: readout.y }} role="status">
          <strong className="mono">{fmt(readout.raw)}</strong>
          <span className="small">{layerInfo ? layerInfo.label : ''} · {stepLabel(hours, step)}</span>
          <span className="mono small muted">fila {readout.rowSouth} (desde el sur) · col {readout.col}</span>
        </div>
      )}

      <BasemapSwitch basemap={basemap} onBasemap={chooseBasemap} opacity={opacity} onOpacity={setOpacity} places={places} onPlaces={() => setPlaces((v) => !v)} />
      <ZoomStack
        onIn={() => changeZoom(Math.min(ZOOM_MAX, +(zoom + ZOOM_STEP).toFixed(1)))}
        onOut={() => changeZoom(Math.max(ZOOM_MIN, +(zoom - ZOOM_STEP).toFixed(1)))}
        onReset={() => changeZoom(ZOOM_MIN)}
        canIn={zoom < ZOOM_MAX}
        canOut={zoomed}
        cells={cells}
        onCells={() => setCells((v) => !v)}
      />
      <ScaleTag attribution={base.attribution} />
      <Compass sector={selected} />
    </section>
  )
}
