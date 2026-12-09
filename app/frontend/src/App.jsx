import { useState } from 'react'
import Backdrop from './components/Backdrop'
import TopBar from './components/TopBar'
import NavBar from './components/NavBar'
import PriorityList from './components/PriorityList'
import Legend from './components/Legend'
import MapView from './components/map/MapView'
import SectorPanel from './components/panel/SectorPanel'
import Timeline from './components/Timeline'
import { useForecast } from './hooks/useForecast'

export default function App() {
  const f = useForecast()
  const [tab, setTab] = useState('alertas')
  const [fires, setFires] = useState(true)

  if (f.error) return <div className="app-state">No se pudo cargar el pronóstico: {f.error}</div>
  if (f.loading || !f.selected) return <div className="app-state">Cargando pronóstico…</div>

  return (
    <div className="app">
      <Backdrop />
      <TopBar layer={f.layer} onLayer={f.setLayer} />
      <NavBar tab={tab} onTab={setTab} />
      <div className="side">
        <PriorityList ranking={f.ranking} series={f.series} step={f.step} selectedId={f.selectedId} onSelect={f.setSelectedId} />
        <Legend layer={f.layer} fires={fires} onFires={() => setFires((v) => !v)} />
      </div>
      <MapView now={f.now} series={f.series} grid={f.grid} layer={f.layer} selected={f.selected} onSelect={f.setSelectedId} showFires={fires} />
      <SectorPanel tab={tab} sector={f.selected} series={f.series} step={f.step} />
      <Timeline step={f.step} onStep={f.setStep} playing={f.playing} onTogglePlay={f.togglePlay} />
    </div>
  )
}
