export const LAYERS = [
  { id: 'riesgo', label: 'Riesgo', icon: 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-2 1-4 2-5 0 2 1 3 2 3 0-4 1-6 2-9z' },
  { id: 'hum', label: 'Humedad', icon: 'M12 3c3 5 6 8 6 12a6 6 0 0 1-12 0c0-4 3-7 6-12z' },
  { id: 'temp', label: 'Temperatura', icon: 'M10 4a2 2 0 0 1 4 0v10a4 4 0 1 1-4 0z' },
  { id: 'viento', label: 'Viento', icon: 'M3 9h12a3 3 0 1 0-3-3M3 15h16a3 3 0 1 1-3 3' }
]

export const RAMPS = {
  riesgo: {
    title: 'Índice de riesgo (0–100)',
    stops: [[0, '#3FB8E0', 0.35], [0.45, '#FFD23F', 0.75], [0.7, '#FF7A3D', 0.85], [1, '#E0303A', 0.9]],
    marks: [[0, 'Bajo 0–44'], [0.45, 'Moderado 45–69'], [0.7, 'Alto 70–100']],
    hint: 'Cada cuadro mide 3 km. Más intenso = más riesgo.'
  },
  hum: {
    title: 'Humedad relativa',
    stops: [[0, '#E8622C', 0.8], [0.3, '#F6B13D', 0.8], [0.6, '#5CC6E8', 0.8], [1, '#1C5FD1', 0.8]],
    marks: [[0, 'Seca 0 %'], [1, 'Húmeda 100 %']],
    hint: 'Cada cuadro mide 3 km. Más naranja = más seco.'
  },
  temp: {
    title: 'Temperatura',
    stops: [[0, '#2B6FE0', 0.8], [0.33, '#6FD3C8', 0.8], [0.66, '#FFB23D', 0.8], [1, '#E8452C', 0.8]],
    marks: [[0, 'Fría −10 °C'], [1, 'Cálida 25 °C']],
    hint: 'Cada cuadro mide 3 km. Más rojo = más calor.'
  },
  viento: {
    title: 'Viento',
    stops: [[0, '#D8F3FF', 0.4], [0.5, '#6FB4F0', 0.75], [1, '#3A3FC9', 0.9]],
    marks: [[0, 'Calma 0 m/s'], [1, 'Fuerte 15 m/s']],
    hint: 'Cada cuadro mide 3 km. Más oscuro = más viento.'
  }
}

const clamp01 = (x) => Math.max(0, Math.min(1, x))
const hexRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))

export function layerColor(layer, v) {
  const stops = RAMPS[layer].stops
  const x = clamp01(v)
  for (let i = 1; i < stops.length; i++) {
    const [p1, c1, a1] = stops[i]
    const [p0, c0, a0] = stops[i - 1]
    if (x <= p1) {
      const t = (x - p0) / (p1 - p0)
      const rgb0 = hexRgb(c0)
      const rgb1 = hexRgb(c1)
      return { rgb: rgb0.map((c, k) => Math.round(c + (rgb1[k] - c) * t)), alpha: a0 + (a1 - a0) * t }
    }
  }
  const [, c, a] = stops[stops.length - 1]
  return { rgb: hexRgb(c), alpha: a }
}

export const rampGradient = (layer) => `linear-gradient(90deg, ${RAMPS[layer].stops.map(([p, c]) => `${c} ${Math.round(p * 100)}%`).join(', ')})`

export function layerValue(layer, z) {
  if (layer === 'hum') return `${z.rh}%`
  if (layer === 'temp') return `${z.temp}°`
  if (layer === 'viento') return z.kmh
  return z.score
}
