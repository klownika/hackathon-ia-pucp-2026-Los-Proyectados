import { tilesFor } from '../../lib/mapView'

export default function TileLayer({ base, view, zoom, rect, className = '' }) {
  return (
    <div className={`tiles ${className}`} aria-hidden="true">
      {tilesFor(view, zoom, rect, base.maxZoom).map((t) => (
        <img
          key={`${base.id}/${t.z}/${t.x}/${t.y}`}
          src={base.url(t)}
          alt=""
          draggable="false"
          className="tile"
          style={{ left: t.left, top: t.top, width: t.size + 0.5, height: t.size + 0.5 }}
          onLoad={(e) => e.currentTarget.classList.add('ok')}
        />
      ))}
    </div>
  )
}
