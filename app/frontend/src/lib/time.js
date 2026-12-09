import { START_HOUR, STEP_HOURS } from '../data/mockForecast'

const DAYS = ['Dom', 'Lun', 'Mar', 'Mié']

export const hourLabel = (step) => String((START_HOUR + STEP_HOURS * step) % 24).padStart(2, '0') + ':00'
export const dayLabel = (step) => DAYS[Math.floor((START_HOUR + STEP_HOURS * step) / 24)]
export const stepLabel = (step) => `${dayLabel(step)} ${hourLabel(step)}`
