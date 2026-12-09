import { LEVELS, levelOf, peakStep } from '../lib/risk'
import { dayLabel, hourLabel, stepLabel } from '../lib/time'
import { useFlip } from '../hooks/useAnimated'

export default function PriorityList({ ranking, series, hours, step, selectedId, onSelect }) {
  const order = ranking.map((z) => z.id).join(',')
  const flipRef = useFlip(order)
  return (
    <section aria-label="Prioridad territorial" className="ice sky card priority rise">
      <div className="card-head">
        <h2>Revisar primero</h2>
        <span className="mono muted small">{stepLabel(hours, step)}</span>
      </div>
      <ol className="priority-list">
        {ranking.map((z, i) => {
          const lv = LEVELS[levelOf(z.score)]
          const p = peakStep(series, z.id)
          return (
            <li key={z.id} ref={flipRef(z.id)}>
              <button
                type="button"
                className={selectedId === z.id ? 'rank-row on' : 'rank-row'}
                aria-current={selectedId === z.id ? 'true' : undefined}
                onClick={() => onSelect(z.id)}
              >
                <span className="mono rank-pos" aria-hidden="true">{i + 1}</span>
                <span className="rank-text">
                  <strong title={z.name}>{z.name}</strong>
                  <span className="mono muted small">pico {dayLabel(hours, p).toLowerCase()} {hourLabel(hours, p)}</span>
                  <span className="mono muted small rank-alt">{z.alt != null ? `${z.alt} m` : 'altitud n/d (demo)'}</span>
                </span>
                <span className="orb mono score-ball" style={{ background: lv.ball, color: lv.fg }} aria-label={`índice ${z.score}, riesgo ${lv.label}`}>
                  {z.score}
                </span>
              </button>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
