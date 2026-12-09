import { useState } from 'react'
import Backdrop from './components/Backdrop'
import TopBar from './components/TopBar'
import NavBar from './components/NavBar'
import PriorityList from './components/PriorityList'
import Legend from './components/Legend'
import MapView from './components/map/MapView'
import SectorPanel from './components/panel/SectorPanel'
import Timeline from './components/Timeline'
import StatusScreen from './components/StatusScreen'
import { useForecast } from './hooks/useForecast'

export default function App() {
  const f = useForecast()
  const [tab, setTab] = useState('alertas')
  const [fires, setFires] = useState(true)

  if (f.phase !== 'ready' || !f.selected || !f.grid || !f.domain) {
    return <StatusScreen phase={f.phase} problem={f.problem} onRetry={f.retry} />
  }

  return (
    <div className="app">
      <Backdrop />
      <TopBar layer={f.layer} onLayer={f.setLayer} meta={f.meta} problem={f.problem} />
      <NavBar tab={tab} onTab={setTab} />
      <div className="side">
        <PriorityList
          ranking={f.ranking}
          series={f.series}
          hours={f.hours}
          step={f.step}
          selectedId={f.selectedId}
          onSelect={f.setSelectedId}
        />
        <Legend layer={f.layer} grid={f.grid} features={f.features} fires={fires} onFires={() => setFires((v) => !v)} />
      </div>
      <MapView
        now={f.now}
        series={f.series}
        hours={f.hours}
        step={f.step}
        grid={f.grid}
        layer={f.layer}
        selected={f.selected}
        onSelect={f.setSelectedId}
        showFires={fires && f.features.fires}
        fires={f.fires}
        domain={f.domain}
      />
      <SectorPanel tab={tab} sector={f.selected} series={f.series} hours={f.hours} step={f.step} features={f.features} meta={f.meta} />
      <Timeline hours={f.hours} step={f.step} onStep={f.setStep} playing={f.playing} onTogglePlay={f.togglePlay} />
    </div>
  )
}
