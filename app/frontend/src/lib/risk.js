import { dayLabel, hourLabel } from './time'

export const LEVELS = {
  alto: { label: 'Alto', ball: 'radial-gradient(circle at 35% 30%,#FFE3CF,#F09A6E 55%,#D9643F)', fg: '#fff', ring: '#FFB28A', text: '#C2502C' },
  moderado: { label: 'Moderado', ball: 'radial-gradient(circle at 35% 30%,#FFF6D6,#F2D27C 55%,#D2A93E)', fg: '#4A3500', ring: '#F7DC8E', text: '#9A7410' },
  bajo: { label: 'Bajo', ball: 'radial-gradient(circle at 35% 30%,#E6FBFF,#8FD8E6 55%,#3E9CB8)', fg: '#0E3A5C', ring: '#A6ECF7', text: '#2A7FA0' }
}

export const levelOf = (score) => (score >= 70 ? 'alto' : score >= 45 ? 'moderado' : 'bajo')

const DIRS = ['norte', 'noreste', 'este', 'sureste', 'sur', 'suroeste', 'oeste', 'noroeste']
export const directionName = (deg) => DIRS[Math.round(deg / 45) % 8]

export function peakStep(series, id) {
  const values = series.map((f) => f.find((z) => z.id === id).score)
  return values.indexOf(Math.max(...values))
}

export function criticalWindow(series, id) {
  const values = series.map((f) => f.find((z) => z.id === id).score)
  const peak = values.indexOf(Math.max(...values))
  const high = values.map((v, k) => (v >= 70 && dayLabel(k) === dayLabel(peak) ? k : -1)).filter((k) => k >= 0)
  if (!high.length) return `${dayLabel(peak)} ${hourLabel(peak)} – ${hourLabel(peak + 1)}`
  return `${dayLabel(peak)} ${hourLabel(high[0])} – ${hourLabel(high[high.length - 1] + 1)}`
}
