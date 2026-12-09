const TILE = 256

export const merc = (lat, lon) => {
  const s = Math.sin((lat * Math.PI) / 180)
  return { x: (lon + 180) / 360, y: 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI) }
}

export const unmerc = (x, y) => ({ lon: x * 360 - 180, lat: (Math.atan(Math.sinh(Math.PI * (1 - 2 * y))) * 180) / Math.PI })

export function makeView(bounds, size, pad = 0.05) {
  const [[south, west], [north, east]] = bounds
  const nw = merc(north, west)
  const se = merc(south, east)
  const scale = Math.min(size.w / (se.x - nw.x), size.h / (se.y - nw.y)) * (1 - pad)
  const left = (nw.x + se.x) / 2 - size.w / 2 / scale
  const top = (nw.y + se.y) / 2 - size.h / 2 / scale
  const pctX = (x) => (((x - left) * scale) / size.w) * 100
  const pctY = (y) => (((y - top) * scale) / size.h) * 100
  return {
    scale,
    left,
    top,
    size,
    toPct: (lat, lon) => {
      const m = merc(lat, lon)
      return { x: pctX(m.x), y: pctY(m.y) }
    },
    fromPct: (x, y) => unmerc(left + ((x / 100) * size.w) / scale, top + ((y / 100) * size.h) / scale),
    domain: { x: pctX(nw.x), y: pctY(nw.y), w: pctX(se.x) - pctX(nw.x), h: pctY(se.y) - pctY(nw.y) }
  }
}

export function tilesFor(view, zoom, rect, maxZoom) {
  const z = Math.max(1, Math.min(maxZoom, Math.round(Math.log2((view.scale * zoom) / TILE) + 0.3)))
  const n = 2 ** z
  const px = view.scale / n
  const x0 = Math.floor((view.left + rect.x / view.scale) * n)
  const x1 = Math.floor((view.left + (rect.x + rect.w) / view.scale) * n)
  const y0 = Math.max(0, Math.floor((view.top + rect.y / view.scale) * n))
  const y1 = Math.min(n - 1, Math.floor((view.top + (rect.y + rect.h) / view.scale) * n))
  const tiles = []
  for (let y = y0; y <= y1; y++) {
    for (let x = x0; x <= x1; x++) {
      tiles.push({ z, x: ((x % n) + n) % n, y, left: (x / n - view.left) * view.scale, top: (y / n - view.top) * view.scale, size: px })
    }
  }
  return tiles
}
