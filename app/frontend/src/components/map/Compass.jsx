import { directionName } from '../../lib/risk'
import { useShortestAngle } from '../../hooks/useAnimated'

export default function Compass({ sector }) {
  const known = sector.dir != null
  const deg = useShortestAngle(known ? sector.dir + 180 : 0)
  return (
    <div className="ice compass" role="img" aria-label={`Viento en ${sector.name}: ${sector.kmh} km/h${known ? ` desde el ${directionName(sector.dir)}` : ''}`}>
      <svg viewBox="0 0 104 104" aria-hidden="true">
        <circle cx="52" cy="52" r="40" fill="none" stroke="#C9E2F2" strokeWidth="1.5" />
        <g stroke="#7FA9C9" strokeWidth="1.5">
          <line x1="52" y1="10" x2="52" y2="16" />
          <line x1="52" y1="88" x2="52" y2="94" />
          <line x1="10" y1="52" x2="16" y2="52" />
          <line x1="88" y1="52" x2="94" y2="52" />
        </g>
        <text x="52" y="27" textAnchor="middle" className="cardinal north">N</text>
        <text x="80" y="56" textAnchor="middle" className="cardinal">E</text>
        <text x="52" y="85" textAnchor="middle" className="cardinal">S</text>
        <text x="24" y="56" textAnchor="middle" className="cardinal">O</text>
        <g className="needle" style={{ transform: `rotate(${deg}deg)`, opacity: known ? 1 : 0.25 }}>
          <path d="M52 30 L58 56 L52 52 L46 56 Z" fill="#2F74B5" />
        </g>
      </svg>
      <span className="mono compass-speed">{sector.kmh} km/h</span>
    </div>
  )
}
