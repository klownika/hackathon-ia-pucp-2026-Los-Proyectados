export const BASEMAPS = [
  {
    id: 'satelite',
    label: 'Satélite',
    icon: 'M2 20L9 8l4 6 3-4 6 10z',
    url: (t) => `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${t.z}/${t.y}/${t.x}`,
    maxZoom: 17,
    attribution: 'Imágenes © Esri, Maxar, Earthstar Geographics'
  },
  {
    id: 'plano',
    label: 'Plano',
    icon: 'M9 4L3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14',
    url: (t) => `https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/${t.z}/${t.y}/${t.x}`,
    maxZoom: 17,
    attribution: 'Mapa © Esri, HERE, Garmin, USGS, © colaboradores de OpenStreetMap'
  }
]

const KEY = 'pulso.basemap'

export function loadBasemap() {
  try {
    const saved = window.localStorage.getItem(KEY)
    if (BASEMAPS.some((b) => b.id === saved)) return saved
  } catch {
    return BASEMAPS[0].id
  }
  return BASEMAPS[0].id
}

export function saveBasemap(id) {
  try {
    window.localStorage.setItem(KEY, id)
  } catch {
    return
  }
}
