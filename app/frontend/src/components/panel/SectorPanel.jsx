import { useState } from 'react'
import SectorHeader from './SectorHeader'
import AlertsView from './AlertsView'
import AnalysisView from './AnalysisView'
import ReportsView from './ReportsView'
import AvisoDialog from './AvisoDialog'
import { criticalWindow, levelOf } from '../../lib/risk'

export default function SectorPanel({ tab, sector, series, hours, step, features, meta }) {
  const [done, setDone] = useState({ 'carhuaz-0': true })
  const [avisoOpen, setAvisoOpen] = useState(false)
  const [log, setLog] = useState({})
  const critical = criticalWindow(series, sector.id, hours)

  return (
    <aside aria-live="polite" className="deep panel rise">
      <SectorHeader sector={sector} />
      {tab === 'alertas' && (
        <AlertsView
          sector={sector}
          critical={critical}
          features={features}
          done={done}
          onToggle={(key) => setDone((d) => ({ ...d, [key]: !d[key] }))}
          onAviso={() => setAvisoOpen(true)}
        />
      )}
      {tab === 'analisis' && <AnalysisView sector={sector} series={series} hours={hours} step={step} features={features} />}
      {tab === 'reportes' && <ReportsView />}
      {avisoOpen && (
        <AvisoDialog
          sector={sector}
          level={levelOf(sector.score)}
          critical={critical}
          step={step}
          hours={hours}
          source={meta.source}
          log={log[sector.id] || []}
          onLog={(entry) => setLog((l) => ({ ...l, [sector.id]: [...(l[sector.id] || []), entry] }))}
          onClose={() => setAvisoOpen(false)}
        />
      )}
    </aside>
  )
}
