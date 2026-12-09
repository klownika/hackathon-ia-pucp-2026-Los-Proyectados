import { LEVELS, levelOf, peakStep } from '../lib/risk'
import { dayLabel, hourLabel, stepLabel } from '../lib/time'

export default function PriorityList({ ranking, series, step, selectedId, onSelect }) {
  return (
    <section aria-label="Prioridad territorial" className="ice sky card priority rise">
      <div className="card-head">
        <h2>Revisar primero</h2>
        <span className="mono muted small">{stepLabel(step)}</span>
      </div>
      <div className="priority-list">
        {ranking.map((z) => {
          const lv = LEVELS[levelOf(z.score)]
          const p = peakStep(series, z.id)
          return (
            <button key={z.id} type="button" className={selectedId === z.id ? 'rank-row on' : 'rank-row'} onClick={() => onSelect(z.id)}>
              <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M2 19 L9 8 L13 13 L16 9 L22 19 Z" fill="#7DB8E0" />
                <path d="M9 8 L11 11 L9 10.5 L7.5 11 Z M16 9 L17.6 11.5 L16 11 L14.8 11.8 Z" fill="#fff" />
              </svg>
              <span className="rank-text">
                <strong>{z.name}</strong>
                <span className="mono muted small">{z.alt} m · pico {dayLabel(p).toLowerCase()} {hourLabel(p)}</span>
              </span>
              <span className="orb mono score-ball" style={{ background: lv.ball, color: lv.fg }}>{z.score}</span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
