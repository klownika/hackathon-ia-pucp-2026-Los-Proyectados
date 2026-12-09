import { SECTORS } from './sectors'

export const STEPS = 25
export const STEP_HOURS = 3
export const START_HOUR = 19
export const GRID_COLS = 14
export const GRID_ROWS = 28

const clamp = (v, min, max) => Math.max(min, Math.min(max, v))

export const dayFactor = (step) => {
  const local = (START_HOUR + STEP_HOURS * step) % 24
  return Math.max(0, Math.sin((Math.PI * (local - 6)) / 12))
}

const riskIndex = (rh, wind, temp) =>
  clamp(Math.round((100 - rh) * 0.6 + wind * 4 + (temp - 5) * 1.1), 0, 100)

export function forecastAt(step) {
  const d = dayFactor(step)
  return SECTORS.map((z) => {
    const rh = Math.round(z.rh - 38 * d)
    const wind = z.w + 4.5 * d
    const temp = Math.round(z.t + 9 * d)
    const dz = (z.alt - 2900) / 1000
    const tempGfs = Math.round(temp + 6.5 * dz)
    const rhGfs = Math.round(Math.min(100, rh + 9 * dz))
    return {
      ...z,
      rh,
      kmh: Math.round(wind * 3.6),
      temp,
      score: riskIndex(rh, wind, temp),
      tempGfs,
      scoreGfs: riskIndex(rhGfs, 4 + 3 * d, tempGfs)
    }
  })
}

export function forecastSeries() {
  return Array.from({ length: STEPS }, (_, k) => forecastAt(k))
}

export function gridField(step, layer) {
  const d = dayFactor(step)
  const cells = []
  for (let r = 0; r < GRID_ROWS; r++) {
    for (let q = 0; q < GRID_COLS; q++) {
      const ridge = Math.exp(-Math.pow((q - (9 - r * 0.12)) / 2.2, 2))
      const valley = Math.exp(-Math.pow((q - (5 - r * 0.05)) / 1.8, 2))
      const n = 0.5 + 0.5 * Math.sin(r * 1.7 + q * 2.3)
      let x
      if (layer === 'temp') x = 0.25 + 0.5 * valley + 0.25 * d - 0.45 * ridge
      else if (layer === 'hum') x = 0.55 + 0.35 * ridge - 0.4 * d + 0.08 * n
      else if (layer === 'viento') x = 0.2 + 0.55 * ridge + 0.25 * d + 0.1 * n
      else x = 0.15 + 0.55 * valley * d + 0.25 * ridge * d + 0.1 * n
      cells.push(clamp(x, 0, 1))
    }
  }
  return cells
}
