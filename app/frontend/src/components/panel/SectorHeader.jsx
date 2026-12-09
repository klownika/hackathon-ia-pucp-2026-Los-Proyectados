import { LEVELS, levelOf } from '../../lib/risk'
import { useCountUp } from '../../hooks/useAnimated'

export default function SectorHeader({ sector }) {
  const lv = LEVELS[levelOf(sector.score)]
  const shown = useCountUp(sector.score)
  return (
    <div className="sector-head">
      <div className="gauge">
        <svg width="108" height="108" viewBox="0 0 112 112" aria-hidden="true">
          <circle cx="56" cy="56" r="47" fill="rgba(255,255,255,.12)" stroke="rgba(255,255,255,.22)" strokeWidth="10" />
          <circle className="ring" cx="56" cy="56" r="47" fill="none" stroke={lv.ring} strokeWidth="10" strokeLinecap="round" strokeDasharray={`${Math.round(2.95 * shown)} 296`} transform="rotate(-90 56 56)" />
        </svg>
        <span className="mono gauge-value" aria-label={`Índice ${sector.score}`}>{shown}</span>
      </div>
      <div className="sector-title">
        <span className="mono small" style={{ color: lv.ring }}>RIESGO {lv.label.toUpperCase()}</span>
        <h2>{sector.name}</h2>
        <span className="soft small">{sector.basin ? `${sector.basin} · ` : ''}{sector.alt != null ? `${sector.alt} m` : 'altitud n/d (demo)'}{sector.lat != null ? ` · ${sector.lat.toFixed(3)}°, ${sector.lon.toFixed(3)}°` : ''}</span>
      </div>
    </div>
  )
}
