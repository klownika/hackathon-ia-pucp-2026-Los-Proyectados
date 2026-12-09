import { forecastSeries, gridField } from '../data/mockForecast'

const API_URL = import.meta.env.VITE_API_URL

export async function fetchSeries() {
  if (!API_URL) return forecastSeries()
  const res = await fetch(`${API_URL}/forecast/series`)
  if (!res.ok) throw new Error('No se pudo cargar el pronóstico')
  return res.json()
}

export async function fetchGrid(step, layer) {
  if (!API_URL) return gridField(step, layer)
  const res = await fetch(`${API_URL}/forecast/grid?step=${step}&layer=${layer}`)
  if (!res.ok) throw new Error('No se pudo cargar la grilla')
  return res.json()
}
