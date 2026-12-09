import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  USE_API,
  ApiError,
  adaptGrid,
  getFrame,
  getLatestEmission,
  getStatus,
  loadEmission,
  loadMock,
  mockGrid,
  withFrameWind
} from '../api/forecastApi'

const RETRY_MS = 10000
const STATUS_POLL_MS = 120000
const PREFETCH_CONCURRENCY = 3

// phase: loading | pending | offline | error | ready
export function useForecast() {
  const [phase, setPhase] = useState('loading')
  const [problem, setProblem] = useState(null)
  const [data, setData] = useState(null)
  const [grid, setGrid] = useState(null)
  const [frame, setFrame] = useState(null)
  const [step, setStepState] = useState(USE_API ? 0 : 6)
  const [layer, setLayer] = useState('riesgo')
  const [selectedId, setSelectedId] = useState('carhuaz')
  const [playing, setPlaying] = useState(false)
  const [attempt, setAttempt] = useState(0)
  const frames = useRef(new Map())
  const emissionId = useRef(null)

  // 1. status -> latest -> zones (con reintento cada 10 s si falta la emisión).
  useEffect(() => {
    if (!USE_API) {
      setData(loadMock())
      setPhase('ready')
      return undefined
    }
    let cancelled = false
    let retry = null
    const fail = (err) => {
      if (cancelled) return
      const code = err instanceof ApiError ? err.code : 'UNKNOWN'
      setProblem({ code, message: err.message })
      if (code === 'FORECAST_PENDING') setPhase('pending')
      else if (code === 'NETWORK_ERROR' || !navigator.onLine) setPhase('offline')
      else setPhase('error')
      retry = setTimeout(() => setAttempt((a) => a + 1), RETRY_MS)
    }
    ;(async () => {
      try {
        const status = await getStatus()
        if (!status.latest_emission_id) {
          const pending = status.availability === 'pending' || status.refresh_in_progress
          throw new ApiError(
            pending ? 'FORECAST_PENDING' : status.last_error?.code || 'FORECAST_UNAVAILABLE',
            pending ? 'Preparando la primera emisión del pronóstico.' : status.last_error?.message || 'No hay emisiones disponibles.'
          )
        }
        const emission = await getLatestEmission()
        const loaded = await loadEmission(emission)
        if (cancelled) return
        if (emissionId.current !== emission.id) frames.current = new Map()
        emissionId.current = emission.id
        setData(loaded)
        setProblem(null)
        setPhase('ready')
      } catch (err) {
        fail(err)
      }
    })()
    return () => {
      cancelled = true
      clearTimeout(retry)
    }
  }, [attempt])

  // Revisa cada 2 min si el backend publicó una emisión nueva.
  useEffect(() => {
    if (!USE_API || phase !== 'ready') return undefined
    const id = setInterval(async () => {
      try {
        const status = await getStatus()
        if (status.latest_emission_id && status.latest_emission_id !== emissionId.current) setAttempt((a) => a + 1)
      } catch {
        /* el siguiente intento lo reporta */
      }
    }, STATUS_POLL_MS)
    return () => clearInterval(id)
  }, [phase])

  // 2. Cuadros: caché por plazo para que el play sea fluido.
  const loadFrame = useCallback((lead) => {
    const cache = frames.current
    if (!cache.has(lead)) {
      const promise = getFrame(emissionId.current, lead).catch((err) => {
        cache.delete(lead)
        throw err
      })
      cache.set(lead, promise)
    }
    return cache.get(lead)
  }, [])

  // Precarga en segundo plano todos los plazos de la emisión.
  useEffect(() => {
    if (!USE_API || phase !== 'ready' || !data) return
    const leads = data.hours.map((h) => h.lead)
    let index = 0
    const worker = async () => {
      while (index < leads.length) {
        const lead = leads[index++]
        try {
          await loadFrame(lead)
        } catch {
          /* se reintenta al seleccionarlo */
        }
      }
    }
    for (let i = 0; i < PREFETCH_CONCURRENCY; i++) worker()
  }, [phase, data, loadFrame])

  // Una sola hora seleccionada alimenta mapa, lista, ficha y gráfico.
  useEffect(() => {
    if (phase !== 'ready' || !data) return undefined
    if (!USE_API) {
      setGrid(mockGrid(step, layer))
      return undefined
    }
    let cancelled = false
    const lead = data.hours[step].lead
    loadFrame(lead)
      .then((f) => {
        if (cancelled) return
        setFrame(f)
        setGrid(adaptGrid(f, layer))
      })
      .catch((err) => {
        if (cancelled) return
        setProblem({ code: err.code || 'UNKNOWN', message: err.message })
      })
    return () => {
      cancelled = true
    }
  }, [phase, data, step, layer, loadFrame])

  const steps = data ? data.hours.length : 0
  useEffect(() => {
    if (!playing || !steps) return undefined
    const timer = setInterval(() => setStepState((s) => (s + 1) % steps), 700)
    return () => clearInterval(timer)
  }, [playing, steps])

  const setStep = (value) => {
    setPlaying(false)
    setStepState(value)
  }

  const series = data ? data.series : null
  const now = useMemo(() => {
    if (!series) return []
    const zones = series[Math.min(step, series.length - 1)]
    return USE_API && frame && frame.lead_hours === data.hours[step].lead ? withFrameWind(zones, frame) : zones
  }, [series, step, frame, data])
  const ranking = useMemo(() => [...now].sort((a, b) => b.score - a.score), [now])
  const selected = useMemo(() => now.find((z) => z.id === selectedId) || ranking[0], [now, selectedId, ranking])

  return {
    phase,
    problem,
    retry: () => setAttempt((a) => a + 1),
    meta: data?.meta,
    hours: data?.hours || [],
    features: data?.features,
    domain: data?.domain || null,
    fires: data?.fires || [],
    series,
    grid,
    frameLima: frame?.valid_at_lima || null,
    now,
    ranking,
    selected,
    step,
    setStep,
    layer,
    setLayer,
    selectedId: selected?.id,
    setSelectedId,
    playing,
    togglePlay: () => setPlaying((p) => !p)
  }
}
