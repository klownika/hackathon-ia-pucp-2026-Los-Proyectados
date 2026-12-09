import { STEPS } from '../data/mockForecast'
import { stepLabel } from '../lib/time'

export default function Timeline({ step, onStep, playing, onTogglePlay }) {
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
          max={STEPS - 1}
          step="1"
          value={step}
          onChange={(e) => onStep(Number(e.target.value))}
          aria-label="Hora del pronóstico"
          aria-valuetext={stepLabel(step)}
        />
        <div className="mono muted small time-days">
          <span>dom</span><span>lun</span><span>mar</span><span>mié</span>
        </div>
      </div>
      <span className="mono time-chip">{stepLabel(step)}</span>
    </section>
  )
}
