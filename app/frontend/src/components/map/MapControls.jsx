import Icon from '../Icon'
import { BASEMAPS } from '../../lib/basemaps'

export function BasemapSwitch({ basemap, onBasemap, opacity, onOpacity, places, onPlaces }) {
  return (
    <div className="map-top">
      <div role="group" aria-label="Mapa base" className="ice segmented small">
        {BASEMAPS.map((b) => (
          <button key={b.id} type="button" aria-pressed={basemap === b.id} className={basemap === b.id ? 'seg on' : 'seg'} onClick={() => onBasemap(b.id)}>
            <Icon d={b.icon} size={14} />
            {b.label}
          </button>
        ))}
      </div>
      <button type="button" aria-pressed={places} className={places ? 'ice pill on' : 'ice pill'} onClick={onPlaces} title="Nevados y lagunas (ubicación aproximada)">
        <Icon d="M2 20L9 8l4 6 3-4 6 10z" size={14} />
        Lugares
      </button>
      <label className="ice opacity-ctl" title="Transparencia de la grilla del modelo para ver el mapa debajo">
        <span className="small">Grilla</span>
        <input
          type="range"
          min="0"
          max="100"
          step="5"
          value={Math.round(opacity * 100)}
          onChange={(e) => onOpacity(Number(e.target.value) / 100)}
          aria-label="Opacidad de la grilla del modelo"
        />
        <span className="mono small opacity-value">{Math.round(opacity * 100)}%</span>
      </label>
    </div>
  )
}

export function ZoomStack({ onIn, onOut, onReset, canIn = true, canOut = true, cells, onCells }) {
  return (
    <div className="ice zoom-stack">
      <button type="button" aria-label="Acercar" onClick={onIn} disabled={!canIn}>+</button>
      <button type="button" aria-label="Alejar" onClick={onOut} disabled={!canOut}>−</button>
      <button type="button" aria-label="Ver todo el dominio del pronóstico" title="Ver todo el dominio" onClick={onReset}>
        <Icon d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
      </button>
      <button type="button" aria-label="Ver celdas de 3 km del modelo" title="Celdas de 3 km (sin suavizar)" aria-pressed={cells} className={cells ? 'on' : ''} onClick={onCells}>
        <Icon d="M4 4h16v16H4zM9.3 4v16M14.7 4v16M4 9.3h16M4 14.7h16" />
      </button>
    </div>
  )
}

export function ScaleTag({ attribution }) {
  return (
    <div className="scale">
      <span className="mono tag">Callejón de Huaylas · celdas de 3 km</span>
      {attribution && <span className="attribution">{attribution}</span>}
    </div>
  )
}
