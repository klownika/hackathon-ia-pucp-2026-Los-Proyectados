const REPORTS = [
  { title: 'Parte diario para el COER', text: 'PDF con ranking y ventanas críticas' },
  { title: 'Tabla de 72 h (CSV)', text: 'Índice, humedad, temperatura y viento por sector' },
  { title: 'Mensaje para comunidades', text: 'Texto corto para radio o WhatsApp' }
]

export default function ReportsView() {
  return (
    <div className="panel-view pop">
      <strong>Reportes</strong>
      {REPORTS.map((r) => (
        <button key={r.title} type="button" className="report">
          <strong>{r.title}</strong>
          {r.text}
        </button>
      ))}
    </div>
  )
}
