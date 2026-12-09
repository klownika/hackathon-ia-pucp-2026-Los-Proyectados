// Etiquetas de tiempo a partir de los plazos de la emisión (`hours`).
// Cada plazo trae `valid_at_lima` con formato "YYYY-MM-DD HH:00" (UTC−5).
const DAYS = ['Dom', 'Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb']

export function makeHour(lead, validLima, validUtc = null) {
  const [date, time] = validLima.split(' ')
  const day = DAYS[new Date(`${date}T00:00:00Z`).getUTCDay()]
  const hour = time.slice(0, 5)
  return { lead, validLima, validUtc, date, day, hour, label: `${day} ${hour}` }
}

const at = (hours, k) => hours[Math.max(0, Math.min(k, hours.length - 1))]

export const hourLabel = (hours, k) => at(hours, k)?.hour ?? '--:--'
export const dayLabel = (hours, k) => at(hours, k)?.day ?? ''
export const stepLabel = (hours, k) => at(hours, k)?.label ?? ''

// Hora de cierre del plazo k (k + 3 h), aunque k sea el último plazo.
export function endHourLabel(hours, k) {
  if (k + 1 < hours.length) return hours[k + 1].hour
  const h = (Number(hourLabel(hours, k).slice(0, 2)) + 3) % 24
  return `${String(h).padStart(2, '0')}:00`
}

// Días presentes en la emisión con su posición (0–1) en la línea de tiempo.
export function dayTicks(hours) {
  const ticks = []
  hours.forEach((h, k) => {
    if (!ticks.length || ticks[ticks.length - 1].date !== h.date) {
      ticks.push({ date: h.date, day: h.day, pos: hours.length > 1 ? k / (hours.length - 1) : 0 })
    }
  })
  return ticks
}

// "2026-12-08T05:00:00Z" -> "08·12 00:00" en hora de Lima.
export function limaStamp(isoUtc) {
  if (!isoUtc) return ''
  const d = new Date(new Date(isoUtc).getTime() - 5 * 3600 * 1000)
  const p = (n) => String(n).padStart(2, '0')
  return `${p(d.getUTCDate())}·${p(d.getUTCMonth() + 1)} ${p(d.getUTCHours())}:${p(d.getUTCMinutes())}`
}
