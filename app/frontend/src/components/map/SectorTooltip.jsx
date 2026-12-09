import { LEVELS, levelOf } from '../../lib/risk'
import { stepLabel } from '../../lib/time'

export default function SectorTooltip({ sector, peak, hours }) {
  const lv = LEVELS[levelOf(sector.score)]
  return (
    <div className="tooltip-body">
      <div className="tooltip-head">
        <strong>{sector.name}</strong>
        <span className="orb mono score-ball sm" style={{ background: lv.ball, color: lv.fg }}>{sector.score}</span>
      </div>
      <span className="mono small" style={{ color: lv.text }}>
        RIESGO {lv.label.toUpperCase()} · {sector.alt != null ? `${sector.alt} m` : 'altitud n/d (demo)'}
      </span>
      <div className="tooltip-grid">
        <span>Humedad<b className="mono">{sector.rh}%</b></span>
        <span>Viento<b className="mono">{sector.kmh} km/h</b></span>
        <span>Temp.<b className="mono">{sector.temp}°</b></span>
      </div>
      <span className="small tooltip-foot">Pico del índice: <b>{stepLabel(hours, peak)}</b> · clic para ver la ficha</span>
    </div>
  )
}
