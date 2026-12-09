// Geometría de la malla del modelo. domain.lats / domain.lons son centros de celda
// (fila 0 = sur), así que el recuadro dibujado se extiende media celda por lado.
export function gridGeometry(domain) {
  const { lats, lons, rows, cols } = domain
  const dLat = (lats[lats.length - 1] - lats[0]) / (rows - 1)
  const dLon = (lons[lons.length - 1] - lons[0]) / (cols - 1)
  const south = lats[0] - dLat / 2
  const north = lats[lats.length - 1] + dLat / 2
  const west = lons[0] - dLon / 2
  const east = lons[lons.length - 1] + dLon / 2
  return {
    rows,
    cols,
    dLat,
    dLon,
    bounds: [
      [south, west],
      [north, east]
    ],
    // lat/lon -> { rowSouth, col } o null si cae fuera del dominio.
    locate(lat, lon) {
      const rowSouth = Math.round((lat - lats[0]) / dLat)
      const col = Math.round((lon - lons[0]) / dLon)
      if (rowSouth < 0 || rowSouth >= rows || col < 0 || col >= cols) return null
      return { rowSouth, col }
    }
  }
}

// Celda en orden de lectura (norte arriba) para una fila contada desde el sur.
export const cellIndex = (grid, rowSouth, col) => (grid.rows - 1 - rowSouth) * grid.cols + col

export const prefersReducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
