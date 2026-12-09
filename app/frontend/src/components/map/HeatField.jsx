import { useEffect, useRef } from 'react'
import { drawField, fieldColors, mixColors } from '../../lib/heatImage'

const MORPH_MS = 550
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)

export default function HeatField({ values, cols, rows, layer = 'riesgo', cells = false, opacity = 0.75 }) {
  const canvasRef = useRef(null)
  const shown = useRef(null)
  const mode = useRef(cells)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || !values?.length) return undefined
    const target = fieldColors(values, cols, rows, layer, cells)
    const from = shown.current
    const sameShape = from && from.length === target.length && mode.current === cells
    mode.current = cells
    if (!sameShape) {
      shown.current = target
      drawField(canvas, target, cols, rows, cells)
      return undefined
    }
    let start = null
    let raf = 0
    const tick = (now) => {
      if (start == null) start = now
      const t = Math.min(1, (now - start) / MORPH_MS)
      const frame = t === 1 ? target : mixColors(from, target, ease(t))
      shown.current = frame
      drawField(canvas, frame, cols, rows, cells)
      if (t < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [values, cols, rows, layer, cells])

  return <canvas ref={canvasRef} className={cells ? 'heat cells' : 'heat'} style={{ opacity }} aria-hidden="true" />
}
