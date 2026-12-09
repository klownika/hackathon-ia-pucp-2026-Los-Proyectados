export function makeProjection(zoom, focus) {
  const ox = zoom > 1 ? focus.x : 50
  const oy = zoom > 1 ? focus.y : 50
  const fitY = (y) => 9 + y * 0.88
  const project = (x, y) => ({ x: +(ox + (x - ox) * zoom).toFixed(2), y: +(fitY(oy) + (fitY(y) - fitY(oy)) * zoom).toFixed(2) })
  const visible = (p, margin = 3) => p.x > margin && p.x < 100 - margin && p.y > margin && p.y < 100 - margin
  return { ox, oy, project, visible }
}
