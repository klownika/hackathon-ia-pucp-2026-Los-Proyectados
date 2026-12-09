import Icon from './Icon'
import { LAYERS, RAMPS, rampGradient } from '../lib/layers'

const fmt = (x, digits) => (x == null ? '' : x.toFixed(digits))

export default function Legend({ layer, grid, features, fires, onFires }) {
  const info = LAYERS.find((l) => l.id === layer)
  const ramp = RAMPS[layer]
  const hasRange = grid && grid.min != null
  return (
    <section aria-label="Leyenda" className="ice sky card legend rise">
      <strong className="legend-title">
        <span className={`legend-icon li-${layer}`}>
          <Icon d={info.icon} size={15} />
        </span>
        {ramp.title}
      </strong>

      <div className="legend-ramp">
        <span className="ramp-bar" style={{ background: rampGradient(layer) }}>
          {ramp.marks.map(([at]) => (
            <span key={at} className="ramp-tick" style={{ left: `${at * 100}%` }} />
          ))}
        </span>
        <span className={`ramp-labels marks-${ramp.marks.length}`}>
          {ramp.marks.map(([at, label]) => {
            const [name, ...range] = label.split(' ')
            return (
              <span key={at} className="ramp-label">
                <b>{name}</b>
                <span className="mono">{range.join(' ')}</span>
              </span>
            )
          })}
        </span>
      </div>

      <span className="muted small">{ramp.hint}</span>
      {hasRange && (
        <span className="mono small">
          En este plazo: {fmt(grid.min, grid.digits)} – {fmt(grid.max, grid.digits)} {grid.unit}
        </span>
      )}
      <div className="legend-items">
        {features.fires ? (
          <label className="legend-item check">
            <input type="checkbox" checked={fires} onChange={onFires} />
            Focos de calor (FIRMS)
          </label>
        ) : (
          <span className="legend-item muted" title="Aún no hay una fuente FIRMS conectada a la plataforma.">
            Focos de calor (FIRMS) · pendiente
          </span>
        )}
      </div>
    </section>
  )
}
