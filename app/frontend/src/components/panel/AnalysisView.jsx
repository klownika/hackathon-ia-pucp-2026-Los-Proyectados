const x = (k) => 20 + k * 12.5
const y = (v) => (100 - v * 0.9).toFixed(1)

export default function AnalysisView({ sector, series, step }) {
  const local = series.map((f) => f.find((z) => z.id === sector.id))
  const pts = local.map((z, k) => `${x(k)},${y(z.score)}`).join(' ')
  const gfs = local.map((z, k) => `${x(k)},${y(z.scoreGfs)}`).join(' ')
  const diff = Math.abs(sector.tempGfs - sector.temp)

  return (
    <div className="panel-view pop">
      <strong>Índice en las próximas 72 h</strong>
      <svg viewBox="0 0 330 130" role="img" aria-label={`Índice de ${sector.name} en 72 horas`} className="chart">
        <rect x="20" y="10" width="300" height="27" fill="#F08A62" opacity="0.25" />
        <polyline key={`g-${sector.id}`} className="fade" points={gfs} fill="none" stroke="#CDE6F5" strokeWidth="2" strokeDasharray="5 4" />
        <polyline key={`l-${sector.id}`} className="draw" points={pts} fill="none" stroke="#A6ECF7" strokeWidth="3" strokeLinejoin="round" />
        <line className="cursor" x1={x(step)} y1="10" x2={x(step)} y2="100" stroke="#fff" strokeDasharray="3 3" />
        <text x="20" y="118">dom</text>
        <text x="120" y="118">lun</text>
        <text x="220" y="118">mar</text>
        <text x="320" y="118" textAnchor="end">mié</text>
      </svg>
      <div className="chart-legend">
        <span><i className="line solid" />3 km</span>
        <span><i className="line dashed" />GFS · 27 km</span>
      </div>
      <div className="note">
        <strong className="mono">{diff} °C</strong>
        de diferencia en {sector.name} entre el pronóstico global y el de 3 km a esta hora, por la altitud.
      </div>
    </div>
  )
}
