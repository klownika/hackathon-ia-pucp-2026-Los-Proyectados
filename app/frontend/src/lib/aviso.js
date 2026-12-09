export const CHANNELS = [
  { id: 'whatsapp', label: 'WhatsApp', icon: '💬', hint: 'Se abre WhatsApp con el texto listo; eliges el grupo de presidentes comunales y envías tú.', action: 'Abrir en WhatsApp' },
  { id: 'sms', label: 'SMS', icon: '✉', hint: 'Abre la app de mensajes del celular con el texto; sirve donde no hay datos móviles.', action: 'Abrir SMS' },
  { id: 'radio', label: 'Radio', icon: '📻', hint: 'Guion para leer en la radio local o en el altoparlante de la comunidad.', action: 'Marcar como leído en radio' }
]

export function buildMessage(channel, sector, level, critical, source = 'mock') {
  const lvl = level.toUpperCase()
  if (channel === 'radio') {
    return `Atención comunidades de ${sector.name}. La Oficina de Gestión del Riesgo informa: para el ${critical.toLowerCase()} se espera aire seco y viento en las laderas altas. Riesgo ${level} de que un fuego se escape. No queme pastos ni rastrojos en ese horario. Si ve humo, avise a su presidente comunal o llame al 116.`
  }
  return [
    'GRD Huaraz · Aviso preventivo',
    `${sector.name}${sector.basin ? ` (${sector.basin})` : ''}: riesgo ${lvl} (índice ${sector.score}/100).`,
    `Ventana crítica: ${critical} (hora de Lima).`,
    '• No realizar quemas en ese horario.',
    '• Si ve humo o fuego, avise al presidente comunal o llame al 116.',
    source === 'live' ? 'Pronóstico GFS + modelo · Pulso de Ladera' : 'Pronóstico de demostración (datos ilustrativos) · Pulso de Ladera'
  ].join('\n')
}

export function shareHref(channel, text) {
  const enc = encodeURIComponent(text)
  if (channel === 'whatsapp') return `https://wa.me/?text=${enc}`
  if (channel === 'sms') return `sms:?body=${enc}`
  return null
}
