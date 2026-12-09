import { GRID_COLS } from '../../data/mockForecast'
import { cellColor } from '../../lib/layers'

function PlanView() {
  return (
    <svg className="plan fade-in" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
      <rect width="100" height="100" fill="#EEF6FB" />
      <path d="M0 0 L22 0 C18 30 14 60 20 100 L0 100 Z" fill="#E3EEDF" />
      <path d="M44 0 L100 0 L100 100 L86 100 C80 80 72 60 66 40 C60 22 52 10 44 0 Z" fill="#DDEAF5" />
      <path d="M47 0 C55 14 60 26 64 40 C70 58 76 78 82 100" fill="none" stroke="#FFFFFF" strokeWidth="7" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
      <path d="M47 0 C55 14 60 26 64 40 C70 58 76 78 82 100" fill="none" stroke="#B9D7EE" strokeWidth="1.5" strokeDasharray="2 3" vectorEffect="non-scaling-stroke" />
      <path d="M14 0 L22 12 L31 30 L40 48 L48 66 L56 85 L62 100" fill="none" stroke="#7CC3E8" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      <path d="M16 0 L24 12 L33 30 L42 48 L50 66 L58 85 L64 100" fill="none" stroke="#F4C77B" strokeWidth="2.5" strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
      <path d="M42 46 C50 44 58 43 64 42 C68 41 72 40 76 38" fill="none" stroke="#F4C77B" strokeWidth="2" strokeDasharray="4 3" vectorEffect="non-scaling-stroke" />
      <path d="M10 0 L10 100 M90 0 L90 100" fill="none" stroke="#9FB8CC" strokeWidth="1" strokeDasharray="6 4" vectorEffect="non-scaling-stroke" opacity="0.6" />
      <ellipse cx="40" cy="12" rx="2.2" ry="1.4" fill="#5FC4DE" />
      <ellipse cx="47" cy="27" rx="1.8" ry="1" fill="#5FC4DE" />
      <ellipse cx="60" cy="62" rx="1.4" ry="1" fill="#5FC4DE" />
    </svg>
  )
}

function ReliefView() {
  return <div className="relief fade-in" aria-hidden="true" />
}

export default function BaseLayers({ view, grid, layer, showCells, zoom, origin }) {
  const opacity = showCells ? (view === 'plano' ? 0.42 : 0.55) : view === 'plano' ? 0.5 : 0.62
  return (
    <div className="world" style={{ transform: `scale(${zoom})`, transformOrigin: `${origin.x}% ${origin.y}%` }}>
      {view === 'plano' ? <PlanView /> : <ReliefView />}
      <div
        className={showCells ? 'field cells' : 'field smooth'}
        style={{ gridTemplateColumns: `repeat(${GRID_COLS}, minmax(0, 1fr))`, opacity }}
      >
        {grid.map((x, i) => (
          <div key={i} className="cell" style={{ backgroundColor: cellColor(layer, x) }} />
        ))}
      </div>
    </div>
  )
}
