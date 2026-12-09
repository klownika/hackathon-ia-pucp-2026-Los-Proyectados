import { LEVELS, levelOf } from '../../lib/risk'
import { stepLabel } from '../../lib/time'

export default function SectorTooltip({ sector, position, peak }) {
  const lv = LEVELS[levelOf(sector.score)]
  const dx = position.x > 55 ? 'calc(-100% - 34px)' : '34px'
  const dy = position.y > 70 ? '-100%' : '-30%'
  return (
    <div className="ice tooltip" role="tooltip" style={{ left: `${position.x}%`, top: `${position.y}%`, transform: `translate(${dx}, ${dy})` }}>
      <div className="tooltip-head">
        <strong>{sector.name}</strong>
        <span className="orb mono score-ball sm" style={{ background: lv.ball, color: lv.fg }}>{sector.score}</span>
      </div>
      <span className="mono small" style={{ color: lv.text }}>RIESGO {lv.label.toUpperCase()} · {sector.alt} m</span>
      <div className="tooltip-grid">
        <span>Humedad<b className="mono">{sector.rh}%</b></span>
        <span>Viento<b className="mono">{sector.kmh} km/h</b></span>
        <span>Temp.<b className="mono">{sector.temp}°</b></span>
      </div>
      <span className="small">Pico del índice: <b>{stepLabel(peak)}</b> · clic para ver acciones</span>
    </div>
  )
}
