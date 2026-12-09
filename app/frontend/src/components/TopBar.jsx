import Logo from './Logo'
import Icon from './Icon'
import { LAYERS } from '../lib/layers'
import { limaStamp } from '../lib/time'

export default function TopBar({ layer, onLayer, meta, problem }) {
  const issued = meta.issuedLabel || `emisión ${limaStamp(meta.issuedAtUtc)}`
  const stale = meta.freshness === 'stale'
  return (
    <header className="ice topbar rise">
      <div className="brand">
        <Logo />
        <div className="brand-text">
          <strong>Pulso de Ladera</strong>
          <span>Huaraz · Áncash · Cordillera Blanca</span>
        </div>
      </div>
      <div role="group" aria-label="Capa del mapa" className="segmented layers">
        {LAYERS.map((l) => (
          <button key={l.id} type="button" aria-pressed={layer === l.id} className={layer === l.id ? 'seg on' : 'seg'} onClick={() => onLayer(l.id)}>
            <Icon d={l.icon} size={17} />
            {l.label}
          </button>
        ))}
      </div>
      <div className="topbar-meta">
        <span className="mono muted" title={meta.issuedAtUtc ? `issued_at_utc ${meta.issuedAtUtc}` : undefined}>
          {issued}
        </span>
        <span className={`chip mono badge-${meta.source}`} title={meta.warnings.join(' · ') || undefined}>
          {meta.badge}
        </span>
        {stale && (
          <span className="chip mono chip-warn" title="La emisión superó su vigencia o el intervalo de actualización.">
            DESACTUALIZADA
          </span>
        )}
        {problem && (
          <span className="chip mono chip-warn" role="status" title={problem.message}>
            {problem.code === 'NETWORK_ERROR' ? 'SIN CONEXIÓN' : problem.code}
          </span>
        )}
      </div>
    </header>
  )
}
