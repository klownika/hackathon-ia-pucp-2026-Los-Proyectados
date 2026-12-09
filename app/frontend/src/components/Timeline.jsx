import { dayTicks, stepLabel } from '../lib/time'

export default function Timeline({ hours, step, onStep, playing, onTogglePlay }) {
  const ticks = dayTicks(hours)
  const current = hours[step]
  return (
    <section aria-label="Línea de tiempo" className="ice timebar rise">
      <button type="button" className="orb play" aria-label={playing ? 'Pausar' : 'Reproducir 72 h'} onClick={onTogglePlay}>
        {playing ? 'II' : '▶'}
      </button>
      <div className="time-track">
        <input
          className="track"
          type="range"
          min="0"
          max={hours.length - 1}
          step="1"
          value={step}
          onChange={(e) => onStep(Number(e.target.value))}
          aria-label="Hora del pronóstico"
          aria-valuetext={`${stepLabel(hours, step)}, +${current.lead} h`}
        />
        <div className="mono muted small time-days">
          {ticks.map((t) => (
            <span key={t.date} style={{ left: `${t.pos * 100}%` }}>
              {t.day.toLowerCase()}
            </span>
          ))}
        </div>
      </div>
      <span className="mono time-chip" title={`valid_at_lima ${current.validLima}`}>
        {stepLabel(hours, step)} · +{current.lead} h
      </span>
    </section>
  )
}
