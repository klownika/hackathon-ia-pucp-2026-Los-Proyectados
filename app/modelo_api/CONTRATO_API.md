# Contrato de API · Servicio de Modelo e Índice de Condiciones (Steven ↔ Piero / Gaby)

Este documento define el contrato del servicio FastAPI (`app/modelo_api/main.py`) que expone el modelo de superresolución **GFS (~27 km) → WRF (3 km)** de la Cordillera Blanca y el **Índice de Condiciones Favorables a la Propagación de Incendios (ICP)**.

---

## 1. Convenciones geográficas, unidades y tiempo

| Concepto | Entrada GFS (`gfs`) | Salida del modelo (`frames`) |
|---|---|---|
| **Grilla** | `17 × 13` (~0.25° / ~27 km) | `70 × 35` (~3 km) |
| **Latitudes** | `-7.25` a `-11.25` (paso `-0.25°`) | `-10.26` a `-8.40` (según `static.npz`) |
| **Longitudes** | `-79.00` a `-76.00` (paso `+0.25°`) | `-78.03` a `-77.10` (según `static.npz`) |
| **Orientación de filas** | **Fila 0 = Norte**, Col 0 = Oeste | Por defecto **`row0_south`** (**Fila 0 = Sur**, Col 0 = Oeste, igual que `static.npz` y Kaggle). Opcional: `orientation_out="row0_north"` si el cliente web la pide volteada para mapa/canvas. |
| **Variables y unidades** | `[RH (%), T (K), U (m/s), V (m/s)]` | `rh` (`%`, `[0, 100]`), `temp_c` (`°C`), `u` (`m/s`), `v` (`m/s`), `wind_speed` (`m/s`), `fire_index` (`0–100`) |
| **Horas** | `times` en `YYYYMMDDHH` **UTC** | `valid_at_utc` (ISO-8601 UTC), `valid_at_lima` (`UTC−5`, `YYYY-MM-DD HH:00`), `lead_hours` (`0, 3, ..., 72` → **25 cuadros**) |

> **Nota crítica sobre ventana temporal de entrada (`168 h`):**
> El modelo final (`v12`, `models/05_modelo_final/notebook_final.ipynb`) usa lags hasta `t-24 h` / `t+3 h` y medias móviles de hasta `168 h` (7 días). Para reproducir fielmente esa entrada en producción, se recomienda enviar **`past_hours=168` + `forecast_hours=75`** (aprox. `244` horas contiguas en `times` y `gfs`). Si se envía menos historial (mínimo técnico `28` horas), el servicio rellena el borde con el dato más cercano disponible y lo reporta explícitamente en `warnings`.

---

## 2. Endpoints disponibles

### `GET /health`
Verifica que el servicio esté activo y reporta si los pesos reales del modelo están cargados.
- `model_ready` (`bool`): `true` solo cuando `stats_full.npz` y al menos 1 checkpoint `.pt` real de `UNet` (`v12`) están cargados.
- `status_mode`: `"live"` si `model_ready == true`, `"unconfigured"` si faltan artefactos.
- `seeds_loaded` (`int`): cantidad de semillas cargadas (máx. 14).
- `static_source`: `"kaggle"` (si existe `static.npz` real) o `"provisional"`.

### `GET /metadata`
Devuelve la geometría fija de la malla de 3 km (`wrf_lats`, `wrf_lons`, `dem`, límites `bounds`), localidades configuradas y tabla de niveles del índice.

### `POST /downscale`
Recibe una secuencia GFS `(H, 17, 13, 4)` y devuelve los cuadros de superresolución `(25, 70, 35)` para `+0` a `+72 h` cada `3 h`.

**Request JSON:**
```json
{
  "issued_at_utc": "2026-12-08T00:00:00Z",
  "times": ["2026120100", "2026120101", "..."],
  "gfs": [[[[72.0, 285.1, -1.2, 0.8], "..."]]],
  "target_start_utc": "2026120800",
  "horizon_hours": 72,
  "step_hours": 3,
  "orientation_out": "row0_south",
  "allow_demo_fallback": false
}
```

### `POST /fire-index`
Ejecuta el mismo pipeline de superresolución y añade el **Índice de Condiciones Favorables a la Propagación (0–100)** por celda y por zona priorizada (`Caraz`, `Yungay`, `Llanganuco`, `Carhuaz`, `Huaraz`, `Recuay`), cumpliendo el contrato `schema_version: "2"` del frontend.

### `POST /predict-sample`
Ejecuta `/fire-index` sobre una muestra de prueba integrada (útil para verificación de despliegue sin esperar descarga externa).

---

## 3. Estados y errores HTTP

- `200 OK`: respuesta válida (`schema_version: "2"`). Si `allow_demo_fallback=true` y faltan los pesos reales `.pt`, devuelve `status: "demo"` (nunca `"live"`).
- `422 Unprocessable Entity`: grilla distinta de `(H, 17, 13, 4)`, `times` no alineado o desordenado, `NaN`/`Inf`, o temperatura fuera de Kelvin (p. ej. enviada en °C `< 150`).
- `503 Service Unavailable`: pesos reales no exportados todavía en `models/` y `allow_demo_fallback=false` (`detail.code = "MODEL_WEIGHTS_MISSING"`).

---

## 4. Cómo ejecutar y probar en local

```bash
# Desde la raíz del repositorio (con .venv activado)
uvicorn app.modelo_api.main:app --host 0.0.0.0 --port 8001 --reload

# Documentación interactiva Swagger:
# http://localhost:8001/docs

# Pruebas automatizadas con muestra:
pytest app/modelo_api/test_api.py -v
```
