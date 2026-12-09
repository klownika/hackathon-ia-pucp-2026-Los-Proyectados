import Icon from '../Icon'

const VIEWS = [
  { id: 'relieve', label: 'Relieve', icon: 'M2 20L9 8l4 6 3-4 6 10z' },
  { id: 'plano', label: 'Plano', icon: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14' }
]

export function ViewSwitch({ view, onView, places, onPlaces }) {
  return (
    <div className="map-top">
      <div role="group" aria-label="Vista del mapa" className="ice segmented small">
        {VIEWS.map((v) => (
          <button key={v.id} type="button" aria-pressed={view === v.id} className={view === v.id ? 'seg on' : 'seg'} onClick={() => onView(v.id)}>
            <Icon d={v.icon} size={14} />
            {v.label}
          </button>
        ))}
      </div>
      <button type="button" aria-pressed={places} className={places ? 'ice pill on' : 'ice pill'} onClick={onPlaces}>
        <Icon d="M2 20L9 8l4 6 3-4 6 10z" size={14} />
        Lugares
      </button>
    </div>
  )
}

export function ZoomStack({ onIn, onOut, onReset, cells, onCells }) {
  return (
    <div className="ice zoom-stack">
      <button type="button" aria-label="Acercar" onClick={onIn}>+</button>
      <button type="button" aria-label="Alejar" onClick={onOut}>−</button>
      <button type="button" aria-label="Ver todo el callejón" onClick={onReset}>
        <Icon d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
      </button>
      <button type="button" aria-label="Ver celdas de 3 km del modelo" title="Celdas de 3 km" aria-pressed={cells} className={cells ? 'on' : ''} onClick={onCells}>
        <Icon d="M4 4h16v16H4zM9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16" />
      </button>
    </div>
  )
}

export function ScaleBar({ zoom }) {
  return (
    <div className="scale">
      <span className="mono tag">Callejón de Huaylas · celdas de 3 km</span>
      <div className="tag scale-bar">
        <span className="scale-line" style={{ width: Math.round(108 * zoom) }} />
        <span className="mono">9 km</span>
      </div>
    </div>
  )
}
