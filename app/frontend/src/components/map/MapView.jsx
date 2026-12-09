import { useState } from 'react'
import BaseLayers from './BaseLayers'
import Compass from './Compass'
import SectorTooltip from './SectorTooltip'
import { ScaleBar, ViewSwitch, ZoomStack } from './MapControls'
import { makeProjection } from './useMapProjection'
import { FIRES, PLACES } from '../../data/sectors'
import { LEVELS, levelOf, peakStep } from '../../lib/risk'
import { layerValue } from '../../lib/layers'

const PLACE_ICON = { peak: '▲', lake: '◆', river: '〰', pass: '⛰', range: '' }

export default function MapView({ now, series, grid, layer, selected, onSelect, showFires }) {
  const [view, setView] = useState('relieve')
  const [zoom, setZoom] = useState(1)
  const [places, setPlaces] = useState(true)
  const [cells, setCells] = useState(false)
  const [hoverId, setHoverId] = useState(null)

  const { ox, oy, project, visible } = makeProjection(zoom, selected)
  const hovered = hoverId && now.find((z) => z.id === hoverId)

  return (
    <section aria-label="Mapa del pronóstico" className="mapbox rise">
      <BaseLayers view={view} grid={grid} layer={layer} showCells={cells} zoom={zoom} origin={{ x: ox, y: oy }} />
      <div className="map-shine" />

      {places && PLACES.map((p) => {
        const pos = project(p.x, p.y)
        if (!visible(pos, 2)) return null
        return (
          <span key={p.name} className={`place ${p.kind}`} style={{ left: `${pos.x}%`, top: `${pos.y}%` }}>
            {PLACE_ICON[p.kind] && <span className="place-icon">{PLACE_ICON[p.kind]}</span>}
            {p.name}
            {p.note && <span className="mono place-note">{p.note}</span>}
          </span>
        )
      })}

      {showFires && FIRES.map((f, i) => {
        const pos = project(f.x, f.y)
        return <span key={i} aria-label="Foco de calor reportado (FIRMS)" className="orb fire" style={{ left: `${pos.x}%`, top: `${pos.y}%` }} />
      })}

      {now.map((z) => {
        const pos = project(z.x, z.y)
        if (!visible(pos)) return null
        const lv = LEVELS[levelOf(z.score)]
        const isSel = selected.id === z.id
        const ball = layer === 'riesgo' ? lv.ball : 'radial-gradient(circle at 35% 28%, #FFFFFF, #CFEAF8 45%, #6FB4DE)'
        return (
          <button
            key={z.id}
            type="button"
            className="pin"
            style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
            aria-label={`${z.name}, índice ${z.score}, riesgo ${lv.label}`}
            onClick={() => onSelect(z.id)}
            onMouseEnter={() => setHoverId(z.id)}
            onMouseLeave={() => setHoverId(null)}
            onFocus={() => setHoverId(z.id)}
            onBlur={() => setHoverId(null)}
          >
            <span className={isSel ? 'orb mono pin-ball pulse' : 'orb mono pin-ball'} style={{ background: ball, color: layer === 'riesgo' ? lv.fg : '#12406A', borderWidth: isSel ? 3 : 2 }}>
              {layerValue(layer, z)}
            </span>
            <span className="pin-name">{z.name}</span>
          </button>
        )
      })}

      {hovered && <SectorTooltip sector={hovered} position={project(hovered.x, hovered.y)} peak={peakStep(series, hovered.id)} />}

      <ViewSwitch view={view} onView={setView} places={places} onPlaces={() => setPlaces((v) => !v)} />
      <ZoomStack
        onIn={() => setZoom((z) => Math.min(2.2, +(z + 0.4).toFixed(1)))}
        onOut={() => setZoom((z) => Math.max(1, +(z - 0.4).toFixed(1)))}
        onReset={() => setZoom(1)}
        cells={cells}
        onCells={() => setCells((v) => !v)}
      />
      <ScaleBar zoom={zoom} />
      <Compass sector={selected} />
    </section>
  )
}
