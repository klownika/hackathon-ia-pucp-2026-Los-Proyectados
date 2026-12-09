import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { prefersReducedMotion } from '../lib/grid'

// Número que cuenta hasta su nuevo valor (≈500 ms, easing). Sin animación si se pide menos movimiento.
export function useCountUp(target, duration = 500) {
  const [value, setValue] = useState(target)
  const from = useRef(target)
  useEffect(() => {
    if (prefersReducedMotion() || from.current === target) {
      from.current = target
      setValue(target)
      return undefined
    }
    const start = performance.now()
    const a = from.current
    let raf = 0
    const tick = (t) => {
      const k = Math.min(1, (t - start) / duration)
      const eased = 1 - Math.pow(1 - k, 3)
      const v = Math.round(a + (target - a) * eased)
      from.current = v
      setValue(v)
      if (k < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [target, duration])
  return value
}

// Ángulo acumulado que gira siempre por el camino más corto (350° -> 10° gira +20°, no -340°).
export function useShortestAngle(deg) {
  const acc = useRef(deg)
  if (deg != null && acc.current != null) {
    const delta = ((((deg - acc.current) % 360) + 540) % 360) - 180
    acc.current += delta
  } else {
    acc.current = deg
  }
  return acc.current
}

// Animación FLIP: al reordenar una lista, cada elemento se desliza desde su posición anterior.
export function useFlip(keys) {
  const nodes = useRef(new Map())
  const last = useRef(new Map())
  useLayoutEffect(() => {
    const reduced = prefersReducedMotion()
    nodes.current.forEach((el, key) => {
      const top = el.offsetTop
      const prev = last.current.get(key)
      last.current.set(key, top)
      if (reduced || prev == null || prev === top) return
      el.style.transition = 'none'
      el.style.transform = `translateY(${prev - top}px)`
      requestAnimationFrame(() => {
        el.style.transition = 'transform .35s cubic-bezier(.2,.8,.2,1)'
        el.style.transform = ''
      })
    })
  }, [keys])
  return (key) => (el) => {
    if (el) nodes.current.set(key, el)
    else nodes.current.delete(key)
  }
}
