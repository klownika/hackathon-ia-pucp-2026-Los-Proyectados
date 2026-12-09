import Icon from '../Icon'
import { ACTIONS } from '../../data/sectors'
import { directionName } from '../../lib/risk'

export default function AlertsView({ sector, critical, features, done, onToggle, onAviso }) {
  const metrics = [
    { label: 'Temp.', value: `${sector.temp}°C`, note: 'en la celda', warn: false },
    { label: 'Humedad', value: `${sector.rh}%`, note: sector.rh < 30 ? 'bajo 30 %' : 'normal', warn: sector.rh < 30 },
    { label: 'Viento', value: `${sector.kmh} km/h`, note: sector.dir == null ? 'dirección cargando' : `desde el ${directionName(sector.dir)}`, warn: sector.kmh > 25 }
  ]
  const doneCount = ACTIONS.filter((_, i) => done[`${sector.id}-${i}`]).length

  return (
    <div className="panel-view pop">
      <div className="glaze window">
        <Icon d="M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2" size={26} />
        <div>
          <span className="mono tiny">VENTANA CRÍTICA · HORA DE LIMA</span>
          <strong>{critical}</strong>
        </div>
      </div>
      <div className="metrics">
        {metrics.map((m) => (
          <div key={m.label} className={m.warn ? 'metric warn' : 'metric'}>
            <span>{m.label}</span>
            <strong className="mono">{m.value}</strong>
            <span className="metric-note">{m.note}</span>
          </div>
        ))}
      </div>
      {sector.reason && <div className="note small">{sector.reason}</div>}
      <div className="row-between">
        <strong>Acciones preventivas</strong>
        <span className="mono small">{features.actions ? `${doneCount}/${ACTIONS.length}` : 'pendiente'}</span>
      </div>
      {!features.actions && (
        <span className="soft small">Pendiente: el protocolo de acciones se define con la oficina de gestión del riesgo.</span>
      )}
      {features.actions && ACTIONS.map((text, i) => {
        const key = `${sector.id}-${i}`
        const on = !!done[key]
        return (
          <button key={key} type="button" aria-pressed={on} className={on ? 'action on' : 'action'} onClick={() => onToggle(key)}>
            <span className="action-mark">{on ? '✓' : ''}</span>
            <span className="action-text">{text}</span>
          </button>
        )
      })}
      <button type="button" className="glaze cta" onClick={onAviso}>
        <Icon d="M22 2L11 13M22 2l-7 20-4-9-9-4z" />
        Enviar aviso a comunidades
      </button>
    </div>
  )
}
