export const LAYERS = [
  { id: 'riesgo', label: 'Riesgo', icon: 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-2 1-4 2-5 0 2 1 3 2 3 0-4 1-6 2-9z' },
  { id: 'hum', label: 'Humedad', icon: 'M12 3c3 5 6 8 6 12a6 6 0 0 1-12 0c0-4 3-7 6-12z' },
  { id: 'temp', label: 'Temperatura', icon: 'M10 4a2 2 0 0 1 4 0v10a4 4 0 1 1-4 0z' },
  { id: 'viento', label: 'Viento', icon: 'M3 9h12a3 3 0 1 0-3-3M3 15h16a3 3 0 1 1-3 3' }
]

export const LEGENDS = {
  riesgo: { title: 'Índice de riesgo', items: [['#8FD8E6', 'Bajo'], ['#F2D27C', 'Moderado'], ['#F08A62', 'Alto']] },
  hum: { title: 'Humedad relativa', items: [['hsl(40,72%,56%)', 'Seca'], ['hsl(200,72%,56%)', 'Húmeda']] },
  temp: { title: 'Temperatura', items: [['hsl(200,80%,56%)', 'Fría'], ['hsl(25,80%,56%)', 'Cálida']] },
  viento: { title: 'Viento', items: [['hsl(170,60%,82%)', 'Calma'], ['hsl(230,60%,44%)', 'Fuerte']] }
}

export function cellColor(layer, x) {
  if (layer === 'riesgo') return x >= 0.62 ? '#F08A62' : x >= 0.4 ? '#F2D27C' : 'transparent'
  if (layer === 'temp') return `hsl(${Math.round(200 - 175 * x)},80%,56%)`
  if (layer === 'hum') return `hsl(${Math.round(40 + 160 * x)},72%,56%)`
  return `hsl(${Math.round(170 + 60 * x)},60%,${Math.round(82 - 38 * x)}%)`
}

export function layerValue(layer, z) {
  if (layer === 'hum') return `${z.rh}%`
  if (layer === 'temp') return `${z.temp}°`
  if (layer === 'viento') return z.kmh
  return z.score
}
