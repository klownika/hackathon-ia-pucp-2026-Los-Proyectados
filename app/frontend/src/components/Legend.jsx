import { LEGENDS } from '../lib/layers'

export default function Legend({ layer, fires, onFires }) {
  const legend = LEGENDS[layer]
  return (
    <section aria-label="Leyenda" className="ice sky card legend rise">
      <strong>{legend.title}</strong>
      <div className="legend-items">
        {legend.items.map(([color, label]) => (
          <span key={label} className="legend-item">
            <span className="orb dot" style={{ background: color }} />
            {label}
          </span>
        ))}
        <label className="legend-item check">
          <input type="checkbox" checked={fires} onChange={onFires} />
          Focos de calor (FIRMS)
        </label>
      </div>
      <span className="muted small">Cada cuadro mide 3 km. Fuera del recuadro no hay pronóstico.</span>
    </section>
  )
}
