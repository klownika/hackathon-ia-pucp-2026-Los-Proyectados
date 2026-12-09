import { useEffect, useRef, useState } from 'react'
import { CHANNELS, buildMessage, shareHref } from '../../lib/aviso'
import { stepLabel } from '../../lib/time'

export default function AvisoDialog({ sector, level, critical, step, hours, source, log, onLog, onClose }) {
  const [channel, setChannel] = useState('whatsapp')
  const [copied, setCopied] = useState(false)
  const closeRef = useRef(null)
  const current = CHANNELS.find((c) => c.id === channel)
  const text = buildMessage(channel, sector, level, critical, source)
  const href = shareHref(channel, text)

  useEffect(() => {
    closeRef.current?.focus()
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const register = () => onLog(`${current.label} · ${stepLabel(hours, step)} · índice ${sector.score}`)

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
    } catch {
      setCopied(false)
      return
    }
    setCopied(true)
  }

  return (
    <div role="dialog" aria-modal="true" aria-label={`Aviso a comunidades de ${sector.name}`} className="aviso pop">
      <div className="row-between">
        <strong className="aviso-title">Aviso a comunidades · {sector.name}</strong>
        <button ref={closeRef} type="button" aria-label="Cerrar" className="icon-btn" onClick={onClose}>✕</button>
      </div>
      <span className="soft small">¿Por dónde llega a los presidentes comunales y tenientes gobernadores?</span>
      <div role="group" aria-label="Canal" className="channels">
        {CHANNELS.map((c) => (
          <button key={c.id} type="button" aria-pressed={channel === c.id} className={channel === c.id ? 'channel on' : 'channel'} onClick={() => { setChannel(c.id); setCopied(false) }}>
            <span className="channel-icon">{c.icon}</span>
            {c.label}
          </button>
        ))}
      </div>
      <div className="glaze message">{text}</div>
      <span className="soft tiny">{current.hint}</span>
      <div className="aviso-actions">
        {href ? (
          <a href={href} target="_blank" rel="noopener noreferrer" className="glaze cta" onClick={register}>{current.action}</a>
        ) : (
          <button type="button" className="glaze cta" onClick={register}>{current.action}</button>
        )}
        <button type="button" className="ghost" onClick={copy}>{copied ? 'Copiado ✓' : 'Copiar'}</button>
      </div>
      <div className="aviso-log">
        <strong>Registro de avisos</strong>
        {log.length === 0 && <span className="soft small">Aún no se envió ningún aviso para este sector.</span>}
        {log.map((entry, i) => <span key={i} className="mono small">✓ {entry}</span>)}
      </div>
    </div>
  )
}
