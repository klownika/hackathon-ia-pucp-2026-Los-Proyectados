import Logo from './Logo'
import Icon from './Icon'
import { LAYERS } from '../lib/layers'
import { ISSUED_AT } from '../data/sectors'

export default function TopBar({ layer, onLayer }) {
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
        <span className="mono muted">{ISSUED_AT}</span>
        <span className="chip mono">DEMO</span>
      </div>
    </header>
  )
}
