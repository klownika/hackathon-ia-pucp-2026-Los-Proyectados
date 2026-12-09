import Icon from './Icon'

export const TABS = [
  { id: 'alertas', label: 'Alertas', icon: 'M3 11l9-7 9 7v9h-6v-6H9v6H3z' },
  { id: 'analisis', label: 'Análisis', icon: 'M4 19V9M10 19V5M16 19v-7M3 19h18' },
  { id: 'reportes', label: 'Reportes', icon: 'M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5' }
]

export default function NavBar({ tab, onTab }) {
  return (
    <nav aria-label="Secciones" className="ice sky navbar rise">
      {TABS.map((t) => (
        <button key={t.id} type="button" aria-current={tab === t.id ? 'page' : undefined} className={tab === t.id ? 'nav-btn orb on' : 'nav-btn'} onClick={() => onTab(t.id)}>
          <Icon d={t.icon} size={24} />
          <span>{t.label}</span>
        </button>
      ))}
    </nav>
  )
}
