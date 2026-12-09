import { layerColor } from './layers'

const CELL_SCALE = 8
const SMOOTH_SCALE = 6
const SMOOTH_BLUR = 'blur(4px)'
let scratch = null
const EDGE_CELLS = 2.5

function edgeFade(col, row, cols, rows) {
  const dx = Math.min(col + 0.5, cols - col - 0.5) / EDGE_CELLS
  const dy = Math.min(row + 0.5, rows - row - 0.5) / EDGE_CELLS
  const d = Math.max(0, Math.min(1, Math.min(dx, dy)))
  return d * d * (3 - 2 * d)
}

export function fieldColors(values, cols, rows, layer, cells) {
  const out = new Float32Array(cols * rows * 4)
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const v = values[r * cols + c]
      if (v == null) continue
      const i = (r * cols + c) * 4
      const { rgb, alpha } = layerColor(layer, v)
      out[i] = rgb[0]
      out[i + 1] = rgb[1]
      out[i + 2] = rgb[2]
      out[i + 3] = 255 * alpha * (cells ? 1 : edgeFade(c, r, cols, rows))
    }
  }
  return out
}

export function mixColors(from, to, t) {
  const out = new Float32Array(to.length)
  for (let i = 0; i < to.length; i++) out[i] = from[i] + (to[i] - from[i]) * t
  return out
}

function fit(canvas, w, h) {
  if (canvas.width !== w) canvas.width = w
  if (canvas.height !== h) canvas.height = h
  return canvas.getContext('2d')
}

export function drawField(canvas, colors, cols, rows, cells) {
  if (cells) {
    const ctx = fit(canvas, cols * CELL_SCALE, rows * CELL_SCALE)
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const i = (r * cols + c) * 4
        if (colors[i + 3] <= 0) continue
        ctx.fillStyle = `rgba(${colors[i] | 0},${colors[i + 1] | 0},${colors[i + 2] | 0},${colors[i + 3] / 255})`
        ctx.fillRect(c * CELL_SCALE, r * CELL_SCALE, CELL_SCALE - 1, CELL_SCALE - 1)
      }
    }
    return
  }
  if (!scratch) scratch = document.createElement('canvas')
  const sctx = fit(scratch, cols, rows)
  const img = sctx.createImageData(cols, rows)
  img.data.set(colors)
  sctx.putImageData(img, 0, 0)
  const ctx = fit(canvas, cols * SMOOTH_SCALE, rows * SMOOTH_SCALE)
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.imageSmoothingEnabled = true
  ctx.imageSmoothingQuality = 'high'
  ctx.filter = SMOOTH_BLUR
  ctx.drawImage(scratch, 0, 0, canvas.width, canvas.height)
  ctx.filter = 'none'
}
