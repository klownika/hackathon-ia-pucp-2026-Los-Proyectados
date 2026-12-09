// Única capa que habla con el backend (/api/v1, ver app/backend/CONTRATO_WEB.md).
// VITE_API_URL vacío -> datos mock locales. VITE_API_URL=/api/v1 -> backend real.
import { forecastSeries, gridField, GRID_COLS, GRID_ROWS, STEPS, STEP_HOURS, START_HOUR } from '../data/mockForecast'
import { FIRES, ISSUED_AT } from '../data/sectors'
import { makeHour } from '../lib/time'

const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')
export const USE_API = API_URL !== ''

export class ApiError extends Error {
  constructor(code, message, status = 0) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request(path) {
  let res
  try {
    res = await fetch(`${API_URL}${path}`, { headers: { Accept: 'application/json' } })
  } catch {
    throw new ApiError('NETWORK_ERROR', 'No hay conexión con el backend de la plataforma.')
  }
  let body = null
  try {
    body = await res.json()
  } catch {
    body = null
  }
  if (!res.ok) {
    const detail = body && typeof body.detail === 'object' ? body.detail : {}
    throw new ApiError(
      detail.code || `HTTP_${res.status}`,
      detail.message || `El backend respondió HTTP ${res.status}.`,
      res.status
    )
  }
  return body
}

// ---- Rutas del contrato web ----------------------------------------------------------------
export const getStatus = () => request('/status')
export const getLatestEmission = () => request('/emissions/latest')
export const getFrame = (id, leadHours) => request(`/emissions/${id}/frames/${leadHours}`)
export const getZones = (id) => request(`/emissions/${id}/zones`)
export const getZone = (id, zoneId) => request(`/emissions/${id}/zones/${encodeURIComponent(zoneId)}`)

// ---- Adaptador: respuestas del backend -> formato de los componentes --------------------------

// Capa de la UI -> clave de la matriz y escala fija para el color (0–1).
// Las escalas fijas mantienen los colores comparables entre plazos al reproducir.
export const LAYER_FIELDS = {
  riesgo: { key: 'fire_index', min: 0, max: 100, unit: '', digits: 0 },
  hum: { key: 'rh', min: 0, max: 100, unit: '%', digits: 0 },
  temp: { key: 'temp_c', min: -10, max: 25, unit: '°C', digits: 1 },
  viento: { key: 'wind_speed', min: 0, max: 15, unit: 'm/s', digits: 1 }
}

const clamp01 = (x) => Math.max(0, Math.min(1, x))
const BADGES = {
  mock: 'DATOS MOCK',
  demo: 'DATOS ILUSTRATIVOS (GFS sintético)',
  live: 'PRONÓSTICO GFS + MODELO'
}

// Convierte lat/lon a % del recuadro del mapa (norte arriba, oeste a la izquierda).
export function toMapPercent(lat, lon, bounds) {
  return {
    x: +(((lon - bounds.lon_min) / (bounds.lon_max - bounds.lon_min)) * 100).toFixed(2),
    y: +(((bounds.lat_max - lat) / (bounds.lat_max - bounds.lat_min)) * 100).toFixed(2)
  }
}

// Dirección de procedencia del viento (grados, 0 = norte) desde u (este) y v (norte).
const windFrom = (u, v) => (Math.atan2(-u, -v) * (180 / Math.PI) + 360) % 360

function adaptMeta(emission) {
  const source = emission.status === 'live' ? 'live' : 'demo'
  return {
    source,
    badge: BADGES[source],
    emissionId: emission.id,
    issuedAtUtc: emission.issued_at_utc,
    storedAtUtc: emission.stored_at_utc,
    freshness: emission.freshness,
    modelVersion: emission.model_version,
    warnings: emission.warnings || [],
    levels: emission.fire_index_levels || null
  }
}

// Dominio de la malla para el mapa: lats/lons son CENTROS de celda (fila 0 = sur).
function adaptDomain(domain) {
  const { rows, cols, lats, lons, bounds } = domain
  return { rows, cols, lats, lons, bounds, resolutionKm: domain.resolution_km }
}

// Dominio por defecto (mismo recuadro que el backend) para el modo mock.
const MOCK_BOUNDS = { lat_min: -10.25, lat_max: -8.35, lon_min: -78.15, lon_max: -77.22 }
function mockDomain() {
  const lin = (a, b, n) => Array.from({ length: n }, (_, i) => a + ((b - a) * i) / (n - 1))
  return {
    rows: GRID_ROWS,
    cols: GRID_COLS,
    lats: lin(MOCK_BOUNDS.lat_min, MOCK_BOUNDS.lat_max, GRID_ROWS),
    lons: lin(MOCK_BOUNDS.lon_min, MOCK_BOUNDS.lon_max, GRID_COLS),
    bounds: MOCK_BOUNDS,
    resolutionKm: 3
  }
}

// % del recuadro -> lat/lon (para ubicar en el mapa real los puntos del mock).
export function fromMapPercent(x, y, bounds) {
  return {
    lat: bounds.lat_max - (y / 100) * (bounds.lat_max - bounds.lat_min),
    lon: bounds.lon_min + (x / 100) * (bounds.lon_max - bounds.lon_min)
  }
}

// Zonas con serie (detalle de /zones/{id}) -> series[paso][zona].
function adaptSeries(zones, emission) {
  const bounds = emission.domain.bounds
  const steps = emission.hours.length
  // DEM plano de la demo: todas las zonas a la misma altitud -> no es un dato útil.
  const altKnown = new Set(zones.map((z) => z.altitud_m)).size > 1
  return Array.from({ length: steps }, (_, k) =>
    zones.map((z) => {
      const point = z.series[k]
      return {
        id: z.id,
        name: z.nombre,
        basin: null,
        alt: altKnown ? z.altitud_m : null,
        lat: z.lat,
        lon: z.lon,
        row: z.row_south_idx,
        col: z.col_idx,
        ...toMapPercent(z.lat, z.lon, bounds),
        score: point.fire_index,
        rh: Math.round(point.rh),
        temp: Math.round(point.temp_c),
        kmh: Math.round(point.wind_speed * 3.6),
        dir: null,
        reason: z.peak_reason,
        fuelMasked: z.fuel_masked,
        tempGfs: null,
        scoreGfs: null
      }
    })
  )
}

// Matriz 70×35 (fila 0 = sur) -> celdas en orden de lectura con norte arriba.
export function adaptGrid(frame, layer) {
  const spec = LAYER_FIELDS[layer]
  const matrix = frame[spec.key]
  const rows = matrix.length
  const cols = matrix[0].length
  const cells = []
  let min = Infinity
  let max = -Infinity
  for (let r = rows - 1; r >= 0; r--) {
    for (let c = 0; c < cols; c++) {
      const raw = matrix[r][c]
      if (raw < min) min = raw
      if (raw > max) max = raw
      cells.push({ v: clamp01((raw - spec.min) / (spec.max - spec.min)), raw })
    }
  }
  return { rows, cols, cells, min, max, unit: spec.unit, digits: spec.digits }
}

// Completa la dirección del viento de cada zona con el cuadro del plazo actual.
export function withFrameWind(zones, frame) {
  if (!frame) return zones
  return zones.map((z) => ({ ...z, dir: Math.round(windFrom(frame.u[z.row][z.col], frame.v[z.row][z.col])) }))
}

// Carga completa de una emisión: manifiesto + zonas con serie.
export async function loadEmission(emission) {
  const list = await getZones(emission.id)
  const zones = await Promise.all(list.map((z) => getZone(emission.id, z.id)))
  return {
    meta: adaptMeta(emission),
    domain: adaptDomain(emission.domain),
    hours: emission.hours.map((h) => makeHour(h.lead_hours, h.valid_at_lima, h.valid_at_utc)),
    series: adaptSeries(zones, emission),
    features: { gfs: false, fires: false, actions: false, places: false, exactMap: true }
  }
}

// ---- Modo mock -------------------------------------------------------------------------------
function mockHours() {
  // El mock arranca el domingo 06-12-2026 a las 19:00 (hora de Lima).
  const start = Date.UTC(2026, 11, 6, START_HOUR)
  return Array.from({ length: STEPS }, (_, k) => {
    const d = new Date(start + k * STEP_HOURS * 3600 * 1000)
    const p = (n) => String(n).padStart(2, '0')
    const lima = `${d.getUTCFullYear()}-${p(d.getUTCMonth() + 1)}-${p(d.getUTCDate())} ${p(d.getUTCHours())}:00`
    return makeHour(k * STEP_HOURS, lima)
  })
}

export function loadMock() {
  const domain = mockDomain()
  const series = forecastSeries().map((zones) => zones.map((z) => ({ ...z, ...fromMapPercent(z.x, z.y, domain.bounds) })))
  return {
    domain,
    fires: FIRES.map((f) => fromMapPercent(f.x, f.y, domain.bounds)),
    meta: {
      source: 'mock',
      badge: BADGES.mock,
      emissionId: null,
      issuedLabel: ISSUED_AT,
      freshness: 'ready',
      warnings: [],
      levels: null
    },
    hours: mockHours(),
    series,
    features: { gfs: true, fires: true, actions: true, places: true, exactMap: false }
  }
}

export function mockGrid(step, layer) {
  const values = gridField(step, layer)
  return {
    rows: GRID_ROWS,
    cols: GRID_COLS,
    cells: values.map((v) => ({ v, raw: null })),
    min: null,
    max: null,
    unit: '',
    digits: 0
  }
}

