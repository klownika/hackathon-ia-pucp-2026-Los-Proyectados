import { useState } from 'react'
import SectorHeader from './SectorHeader'
import AlertsView from './AlertsView'
import AnalysisView from './AnalysisView'
import ReportsView from './ReportsView'
import AvisoDialog from './AvisoDialog'
import { criticalWindow, levelOf } from '../../lib/risk'

export default function SectorPanel({ tab, sector, series, step }) {
  const [done, setDone] = useState({ 'carhuaz-0': true })
  const [avisoOpen, setAvisoOpen] = useState(false)
  const [log, setLog] = useState({})
  const critical = criticalWindow(series, sector.id)

  return (
    <aside aria-live="polite" className="deep panel rise">
      <SectorHeader sector={sector} />
      {tab === 'alertas' && (
        <AlertsView
          sector={sector}
          critical={critical}
          done={done}
          onToggle={(key) => setDone((d) => ({ ...d, [key]: !d[key] }))}
          onAviso={() => setAvisoOpen(true)}
        />
      )}
      {tab === 'analisis' && <AnalysisView sector={sector} series={series} step={step} />}
      {tab === 'reportes' && <ReportsView />}
      {avisoOpen && (
        <AvisoDialog
          sector={sector}
          level={levelOf(sector.score)}
          critical={critical}
          step={step}
          log={log[sector.id] || []}
          onLog={(entry) => setLog((l) => ({ ...l, [sector.id]: [...(l[sector.id] || []), entry] }))}
          onClose={() => setAvisoOpen(false)}
        />
      )}
    </aside>
  )
}
