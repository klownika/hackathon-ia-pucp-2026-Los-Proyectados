# Pulso de Ladera · Backend de la plataforma

La plataforma recibe el contrato v2 del [servicio de Steven](../modelo_api/CONTRATO_API.md) por HTTP y publica una API de lectura para la web. Cada emisión agrupa 25 mapas WRF, un manifiesto y las series de seis zonas de la Cordillera Blanca. La [metodología del índice](../modelo_api/METODOLOGIA_INDICE.md) documenta sus fuentes, fórmula y límites de interpretación.

## Ejecutar y desplegar

Desde la raíz, con Docker y Docker Compose:

```bash
docker compose up --build -d --wait
curl -fsS http://localhost:3000/health
curl -fsS http://localhost:3000/api/v1/status
curl -fsS http://localhost:3000/api/v1/emissions/latest
```

Swagger está en `http://localhost:3000/docs`. La primera emisión se genera en segundo plano. Consulta `/api/v1/status` hasta que `availability` indique `ready`. Si existe el build en `app/frontend/dist/`, la API lo sirve en la raíz. Un frontend ejecutado en otro origen puede consumir las mismas rutas configurando `CORS_ORIGINS`.

| Variable | Por defecto | Uso |
|---|---|---|
| `PLATFORM_MODE` | `demo` | `demo` consume la muestra sintética de Steven. `live` descarga GFS y requiere el modelo entrenado. |
| `PLATFORM_PORT` | `3000` | Puerto publicado por Compose. |
| `REFRESH_SECONDS` | `10800` | Intervalo de actualización, 3 horas. |
| `RETRY_SECONDS` | `300` | Espera tras una actualización fallida. |
| `MODEL_TIMEOUT_SECONDS` | `300` | Tiempo de espera de lectura del modelo. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Orígenes del frontend separados por comas. |
| `MODEL_API_URL` | `http://modelo:8002` en Compose | URL interna de Steven. Con Uvicorn directo usa `http://127.0.0.1:8002`. |
| `DATABASE_PATH` | `/var/lib/pulso/platform.sqlite3` en Compose | Base SQLite en el volumen `pronosticos`. Con Uvicorn directo usa `app/cache/platform.sqlite3`. |
| `STATIC_FETCH_ELEVATION` | `0` en Compose | Arranca la demo sin consultar elevaciones externas. Con `1`, el servicio de Steven intenta descargar un DEM provisional si carece de datos estáticos. |

Para activar el modo `live`, coloca `stats_full.npz` y los checkpoints entrenados de v12 `unet_FULL_lineal_s*.pt` en `models/`. Compose monta esa carpeta como solo lectura. El formato de exportación está documentado en la [API de Steven](../modelo_api/CONTRATO_API.md).

```bash
PLATFORM_MODE=live docker compose up --build -d --wait
curl -fsS http://localhost:3000/api/v1/status
```

Si reemplazas los artefactos de inferencia, reinicia el contenedor del modelo para cargarlos. La configuración ejecuta un único proceso de actualización y conserva la caché y el historial en el volumen SQLite. Una actualización puntual se puede ejecutar con `docker compose exec plataforma python -m app.backend.pipeline`.

## Contrato para la web

Todas las rutas de pronóstico son `GET` con JSON. Las rutas versionadas usan `/api/v1` y cada emisión indica `schema_version: "2"` del producto meteorológico. El frontend puede consultar `status`, obtener `emissions/latest` y cargar el mapa del plazo seleccionado y las zonas que vaya a mostrar.

| Ruta | Qué devuelve |
|---|---|
| `/health` | La plataforma puede consultar SQLite. |
| `/api/v1/status` | Modo, disponibilidad, edad de la caché, último intento, último error e ID de la emisión más reciente. |
| `/api/v1/emissions?limit=20&offset=0` | Manifiestos históricos del modo activo, ordenados por emisión descendente. Límite por página de 1 a 100. |
| `/api/v1/emissions/latest` | Último manifiesto disponible con `freshness` y `cache_age_seconds`. |
| `/api/v1/emissions/{id}` | Manifiesto con `hours`, `domain`, `units`, `fire_index_levels`, origen, versión del modelo y advertencias. |
| `/api/v1/emissions/{id}/frames/{lead_hours}` | Matrices `rh`, `temp_c`, `u`, `v`, `wind_speed` y `fire_index` con hora de validez. |
| `/api/v1/emissions/{id}/frames/{lead_hours}/cells/{row}/{col}` | Las variables y el ICP de una celda con sus coordenadas y horas. |
| `/api/v1/emissions/{id}/zones` | Picos de ICP en las seis zonas, ordenados por valor descendente. |
| `/api/v1/emissions/{id}/zones/{zone_id}` | Resumen y serie de 25 plazos de la zona. |
| `/api/estado`, `/api/zonas`, `/api/zona/{zid}` | Rutas compatibles con la plantilla anterior. En demo, `gfs_tmin` puede ser `null`. |

### Emisión, horas y grilla

- `issued_at_utc` es la referencia de la plataforma en UTC ISO 8601. En `live` corresponde a la hora UTC truncada de la descarga (`issued_at_kind: "platform_reference"`). Open-Meteo proporciona el GFS más reciente disponible sin exponer en esta consulta el ciclo de inicialización NOAA. La muestra usa una referencia fija (`sample_reference`).
- `stored_at_utc` indica cuándo se publicó el resultado en SQLite. `hours` contiene los plazos `0, 3, …, 72` con `valid_at_utc` y `valid_at_lima`. La hora de Lima usa UTC−5 con formato `YYYY-MM-DD HH:00`. Los campos de zona `row_south_idx` y `col_idx` apuntan al mapa de la misma emisión.
- Cada mapa tiene 70 filas × 35 columnas y resolución nominal de 3 km. Sus índices parten de cero. La fila 0 corresponde al sur y la columna 0 al oeste. Para `[row][col]`, usa `domain.lats[row]` y `domain.lons[col]`. `domain.bounds` contiene los extremos de la malla.
- Las unidades son humedad relativa en %, temperatura en °C y viento en m/s. `u` es positivo al este y `v` al norte. `fire_index` es el índice de condiciones favorables a la propagación de incendios en escala de 0 a 100. Los niveles de Steven son Baja (0–44), Moderada (45–69) y Alta (70–100). Su interpretación es meteorológica y requiere validación con eventos reales antes de estimar probabilidades.
- `status: "demo"` identifica una emisión basada en GFS sintético, aun si el servicio tenía pesos cargados. `inference_status` conserva la clasificación del motor. En `live` la plataforma requiere inferencia con pesos y una ventana GFS contigua de 168 h anteriores, la hora de referencia y 75 h siguientes.

### Caché y errores

Los GET leen SQLite. La descarga y la inferencia ocurren una vez por ciclo de actualización. El backend valida la emisión antes de guardar manifiesto, matrices y zonas en la misma transacción. Las matrices se guardan comprimidas y se sirven con gzip cuando el cliente lo acepta. Una falla de actualización deja disponible la última emisión del mismo modo. Si la vigencia termina o la edad alcanza el intervalo de actualización, la API marca la emisión como `stale`.

| HTTP | Código en `detail.code` | Cuándo aparece |
|---|---|---|
| 404 | `EMISSION_NOT_FOUND`, `FRAME_NOT_FOUND`, `ZONE_NOT_FOUND` | El recurso solicitado no existe en el modo activo. |
| 422 | `INVALID_PARAMETERS` | Parámetro fuera de rango, con detalle en `detail.fields`. |
| 503 | `FORECAST_PENDING` | La primera emisión se está preparando. |
| 503 | `MODEL_WEIGHTS_MISSING`, `MODEL_UNAVAILABLE`, `MODEL_REJECTED_INPUT`, `GFS_UNAVAILABLE`, `INVALID_MODEL_RESPONSE`, `REFRESH_FAILED` | La primera emisión falló. Con caché disponible, consulta `status.last_error` y utiliza el pronóstico almacenado según su vigencia. |
| 503 | `DATABASE_UNAVAILABLE` | Error al consultar el almacenamiento. |

Ejemplo de error:

```json
{"detail":{"code":"FRAME_NOT_FOUND","message":"La emisión no contiene ese plazo horario."}}
```

### Ejemplo de integración

```javascript
async function leer(path) {
  const response = await fetch(`/api/v1${path}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail.message);
  return data;
}

const emision = await leer("/emissions/latest");
const base = `/emissions/${emision.id}`;
const [mapa, zonas] = await Promise.all([
  leer(`${base}/frames/${emision.hours[0].lead_hours}`),
  leer(`${base}/zones`)
]);
const indiceCelda = mapa.fire_index[0][0];
```

## Probar

Con ambos servicios iniciados y la emisión disponible, verifica por HTTP los plazos, el índice, una celda y las zonas desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe -m app.backend.verificar
```

Añade `--gfs-real` para enviar también una ventana de 244 horas de Open-Meteo a `/downscale` y `/fire-index`. La salida muestra el modo de inferencia. Si faltan los pesos entrenados, la prueba usa la interpolación demo con datos GFS reales. El comando funciona también con `python` si el entorno virtual está activado.

Instala `requirements-platform.txt` y `pytest` para las pruebas de plataforma. Para incluir las pruebas de Steven, instala además las dependencias del modelo de `requirements.txt`.

```bash
python -m pytest -q app/backend/test_platform.py
STATIC_FETCH_ELEVATION=0 OMP_NUM_THREADS=2 python -m pytest -q app/modelo_api/test_api.py
```
