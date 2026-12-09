const COPY = {
  loading: { title: 'Cargando pronóstico…', text: 'Consultando la plataforma.' },
  pending: {
    title: 'Preparando la primera emisión',
    text: 'El backend está generando los 25 mapas del pronóstico. Reintentamos cada 10 s.'
  },
  offline: {
    title: 'Sin conexión con la plataforma',
    text: 'Revisa que el backend esté levantado (docker compose up) y tu conexión. Reintentamos cada 10 s.'
  },
  error: { title: 'No se pudo cargar el pronóstico', text: 'Reintentamos cada 10 s.' }
}

export default function StatusScreen({ phase, problem, onRetry }) {
  const copy = COPY[phase] || COPY.loading
  return (
    <div className="app-state" role="status" aria-live="polite">
      <div className="state-box">
        <strong>{copy.title}</strong>
        <span>{copy.text}</span>
        {problem && phase !== 'loading' && (
          <span className="mono small">
            {problem.code} · {problem.message}
          </span>
        )}
        {phase !== 'loading' && (
          <button type="button" className="ghost" onClick={onRetry}>
            Reintentar ahora
          </button>
        )}
      </div>
    </div>
  )
}
