import { dayTicks, stepLabel } from '../../lib/time'

const X0 = 20
const WIDTH = 300
const y = (v) => (100 - v * 0.9).toFixed(1)

export default function AnalysisView({ sector, series, hours, step, features }) {
  const last = Math.max(1, hours.length - 1)
  const x = (k) => X0 + (k * WIDTH) / last
  const local = series.map((f) => f.find((z) => z.id === sector.id))
  const pts = local.map((z, k) => `${x(k)},${y(z.score)}`).join(' ')
  const gfs = features.gfs ? local.map((z, k) => `${x(k)},${y(z.scoreGfs)}`).join(' ') : null
  const diff = features.gfs ? Math.abs(sector.tempGfs - sector.temp) : null
  const ticks = dayTicks(hours)

  return (
    <div className="panel-view pop">
      <strong>Índice en las próximas 72 h</strong>
      <svg viewBox="0 0 330 130" role="img" aria-label={`Índice de ${sector.name} en 72 horas; cursor en ${stepLabel(hours, step)}, valor ${sector.score}`} className="chart">
        <rect x="20" y="10" width="300" height="27" fill="#F08A62" opacity="0.25" />
        {gfs && <polyline key={`g-${sector.id}`} className="fade" points={gfs} fill="none" stroke="#CDE6F5" strokeWidth="2" strokeDasharray="5 4" />}
        <polyline key={`l-${sector.id}`} className="draw" points={pts} fill="none" stroke="#A6ECF7" strokeWidth="3" strokeLinejoin="round" />
        <line className="cursor" x1={x(step)} y1="10" x2={x(step)} y2="100" stroke="#fff" strokeDasharray="3 3" />
        <circle cx={x(step)} cy={y(sector.score)} r="4" fill="#fff" />
        {ticks.map((t) => (
          <text key={t.date} x={X0 + t.pos * WIDTH} y="118" textAnchor={t.pos > 0.95 ? 'end' : 'start'}>
            {t.day.toLowerCase()}
          </text>
        ))}
      </svg>
      <div className="chart-legend">
        <span><i className="line solid" />3 km</span>
        {features.gfs ? (
          <span><i className="line dashed" />GFS · 27 km</span>
        ) : (
          <span className="soft">Comparación GFS · 27 km · pendiente</span>
        )}
      </div>
      {features.gfs ? (
        <div className="note">
          <strong className="mono">{diff} °C</strong>
          de diferencia en {sector.name} entre el pronóstico global y el de 3 km a esta hora, por la altitud.
        </div>
      ) : (
        <div className="note">
          <strong className="mono">{sector.temp} °C · {sector.rh} % · {sector.kmh} km/h</strong>
          en {sector.name} a las {stepLabel(hours, step)} (celda de 3 km del modelo).
        </div>
      )}
    </div>
  )
}
