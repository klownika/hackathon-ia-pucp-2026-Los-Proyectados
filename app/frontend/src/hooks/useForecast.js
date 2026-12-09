import { useEffect, useMemo, useRef, useState } from 'react'
import { fetchGrid, fetchSeries } from '../api/forecastApi'
import { STEPS } from '../data/mockForecast'

export function useForecast() {
  const [series, setSeries] = useState(null)
  const [grid, setGrid] = useState([])
  const [error, setError] = useState(null)
  const [step, setStepState] = useState(6)
  const [layer, setLayer] = useState('riesgo')
  const [selectedId, setSelectedId] = useState('carhuaz')
  const [playing, setPlaying] = useState(false)
  const timer = useRef(null)

  useEffect(() => {
    fetchSeries().then(setSeries).catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    fetchGrid(step, layer).then(setGrid).catch((e) => setError(e.message))
  }, [step, layer])

  useEffect(() => {
    if (!playing) return undefined
    timer.current = setInterval(() => setStepState((s) => (s + 1) % STEPS), 700)
    return () => clearInterval(timer.current)
  }, [playing])

  const setStep = (value) => {
    setPlaying(false)
    setStepState(value)
  }

  const now = series ? series[step] : []
  const selected = useMemo(() => now.find((z) => z.id === selectedId), [now, selectedId])
  const ranking = useMemo(() => [...now].sort((a, b) => b.score - a.score), [now])

  return {
    loading: !series,
    error,
    series,
    grid,
    now,
    ranking,
    selected,
    step,
    setStep,
    layer,
    setLayer,
    selectedId,
    setSelectedId,
    playing,
    togglePlay: () => setPlaying((p) => !p)
  }
}
