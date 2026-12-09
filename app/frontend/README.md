# Pulso de Ladera · App web (React + Vite)

Interfaz principal del producto. Muestra el índice de condiciones favorables a la propagación de incendios y las variables WRF a 3 km para las próximas 72 h, con mapa, línea de tiempo, prioridades por zona y ficha. Consume la API `/api/v1` del backend, descrita en [CONTRATO_WEB.md](../backend/CONTRATO_WEB.md). Sin backend, funciona con datos mock.

Para levantar todo el producto, sigue el [README raíz](../../README.md#cómo-ejecutar).

## Ejecutar

Requisitos: Node.js 18 o superior. Desde `app/frontend/`:

```powershell
Copy-Item .env.example .env     # opcional; sin .env se usa el mock
npm install
npm run dev                     # http://localhost:5173
```

| Comando | Qué hace |
|---|---|
| `npm run dev` | Servidor de desarrollo con recarga en caliente y proxy al backend. |
| `npm run build` | Genera `dist/`. Si existe, [main.py](../backend/main.py) lo sirve en `http://localhost:3000/`. |
| `npm run preview` | Sirve `dist/` en local para revisarlo. |

## Variables

| Variable | Dónde se lee | Valor | Efecto |
|---|---|---|---|
| `VITE_API_URL` | navegador | vacío | Datos mock de `src/data/`. Distintivo **DATOS MOCK**. |
| | | `/api/v1` | Backend real a través del proxy de Vite (o del mismo origen en `:3000`). |
| `BACKEND_URL` | `vite.config.js` | `http://localhost:3000` por defecto | Destino del proxy de `/api` y `/health` en `npm run dev`. |

`VITE_API_URL` se fija al compilar. Para que `dist/` servido por la plataforma use datos reales, compila con `.env` que contenga `VITE_API_URL=/api/v1`. Con el mismo origen no hace falta tocar CORS.

## Adaptador de la API

[`src/api/forecastApi.js`](src/api/forecastApi.js) es la única capa que habla con el backend:

- **Rutas:** `getStatus`, `getLatestEmission`, `getFrame(id, leadHours)`, `getZones(id)` y `getZone(id, zoneId)`. Los errores llegan como `ApiError` con `code` y `message` tomados de `detail.code` y `detail.message`. Un fallo de red se reporta como `NETWORK_ERROR`.
- **Plazos:** `emission.hours` (25 plazos, de 0 a 72 h cada 3 h) se convierte en etiquetas con `valid_at_lima`. Ver [`lib/time.js`](src/lib/time.js).
- **Capas:** `riesgo → fire_index` (0–100), `hum → rh` (%), `temp → temp_c` (°C), `viento → wind_speed` (m/s, mostrado en km/h). El color usa escalas fijas de 0 a 1 (temperatura de −10 a 25 °C; viento de 0 a 15 m/s). La leyenda y el título de cada celda conservan el valor real.
- **Grilla:** las matrices son de 70 × 35 con la fila 0 al sur. Se invierten las filas para dibujar con el norte arriba.
- **Zonas:** se usan solo las que entrega el backend, con su serie de `/zones/{id}`. La posición en el mapa sale de `lat/lon` y `domain.bounds`. La dirección del viento se calcula con `u`/`v` del cuadro en la celda de la zona.
- **Niveles:** Baja 0–44, Moderada 45–69, Alta 70–100, según `fire_index_levels`.
- **Sin dato real** en modo API (se muestran como «pendiente»): comparación con GFS, focos FIRMS y acciones preventivas.

[`src/hooks/useForecast.js`](src/hooks/useForecast.js) carga `status → latest → zones` y luego el cuadro del plazo elegido. Guarda los cuadros en caché y precarga los 25 en segundo plano para que la reproducción sea fluida. Una sola hora seleccionada alimenta mapa, lista, ficha y gráfico.

### Mapa

El mapa no usa librerías de mapas: [`MapView.jsx`](src/components/map/MapView.jsx) proyecta en Mercator el dominio del pronóstico, lo encuadra completo dentro del recuadro y dibuja las teselas, el campo y los pines con la misma cuenta ([`src/lib/mapView.js`](src/lib/mapView.js)). El zoom va de 1× a 2.2× con los botones + y −, hacia la zona seleccionada; la rueda del ratón no hace zoom.

| Vista | Fuente (gratuita, sin clave) | Atribución que se muestra |
| --- | --- | --- |
| Satélite (por defecto) | Esri World Imagery | Imágenes © Esri, Maxar, Earthstar Geographics |
| Plano | Esri World Topo Map | Mapa © Esri, HERE, Garmin, USGS, © colaboradores de OpenStreetMap |

- **Sin conexión:** si las teselas no cargan, en la vista Satélite queda de fondo la ilustración `public/relieve.jpg` (no está georreferenciada). El campo de 3 km y los pines siguen siendo correctos.
- **Lugares:** las posiciones de nevados y lagunas son aproximadas ([`src/data/places.js`](src/data/places.js)). Las lagunas solo aparecen al acercar el mapa, y un nombre se oculta si choca con un pin o con los controles.
- **Transiciones:** al cambiar de hora o de capa, el color de cada celda pasa del valor anterior al nuevo en 0.55 s, sin parpadeo ([`HeatField.jsx`](src/components/map/HeatField.jsx)). El botón de celdas muestra la malla de 3 km sin suavizar.

Estados visibles: cargando; preparando la primera emisión (`FORECAST_PENDING`, reintenta cada 10 s); sin conexión; error con su código; emisión `stale` (chip **DESACTUALIZADA**). El distintivo de origen siempre está visible: **DATOS MOCK**, **DATOS ILUSTRATIVOS (GFS sintético)** para `status: demo` o **PRONÓSTICO GFS + MODELO** para `live`. La barra superior muestra la hora de emisión, y la línea de tiempo el plazo y su `valid_at_lima`.

## Estructura

```text
app/frontend/
  index.html, vite.config.js, package.json, .env.example
  public/                 logo.svg y relieve.jpg (fondo del mapa sin conexión)
  src/
    api/forecastApi.js    rutas /api/v1, errores y adaptador (más el modo mock)
    hooks/useForecast.js  carga, caché de cuadros, hora, capa, zona y reproducción
    data/                 mock y sectores (solo modo mock)
    lib/                  índice y niveles, capas, tiempo, texto de aviso
    components/           TopBar, NavBar, Timeline, PriorityList, Legend, StatusScreen
      map/                mapa, capas base, controles, brújula, tooltip
      panel/              ficha del sector, alertas, análisis, reportes, aviso
    styles/global.css
  piloto/                 piloto HTML original (referencia histórica)
```

Las guías de diseño ([brief visual](DESIGN_BRIEF.md), [contrato del piloto](PILOTO_FRONTEND.md), [propuesta de interacción](PROPUESTA_APP_WEB.md) y [tareas](TAREAS.md)) describen el plan original y siguen sirviendo de criterio visual.
