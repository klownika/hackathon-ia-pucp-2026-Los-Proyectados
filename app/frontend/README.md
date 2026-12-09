# Pulso de Ladera · Frontend

Interfaz web de la plataforma, hecha con React + Vite. Por ahora usa **datos mock** de `src/data/mockForecast.js`. El siguiente paso es consumir la API `/api/v1` del backend, descrita en [CONTRATO_WEB.md](../backend/CONTRATO_WEB.md).

## Requisitos

- Node.js 18 o superior
- Docker y Docker Compose, solo para levantar el backend

## Ejecutar en desarrollo

Desde esta carpeta (`app/frontend/`):

```bash
npm install
npm run dev          # http://localhost:5173
```

Sin `VITE_API_URL` la app usa el mock y no necesita backend.

## Conectar con el backend

1. Desde la raíz del repo, levanta el modelo (`:8002`) y la plataforma (`:3000`):

   ```bash
   docker compose up --build -d --wait
   curl -fsS http://localhost:3000/api/v1/status
   ```

2. Copia `.env.example` a `.env` y define `VITE_API_URL=/api/v1`.
3. Reinicia `npm run dev`.

En desarrollo, Vite redirige `/api` y `/health` a `http://localhost:3000`. Para apuntar a otro backend, usa la variable `BACKEND_URL`, por ejemplo `BACKEND_URL=http://127.0.0.1:3001 npm run dev`. Como el navegador solo ve el origen de Vite, no hace falta tocar `CORS_ORIGINS`.

> **Pendiente:** `src/api/forecastApi.js` todavía llama a `/forecast/series` y `/forecast/grid`. Esas rutas no existen en el backend, que expone `/emissions/latest`, `/emissions/{id}/frames/{lead_hours}` y `/emissions/{id}/zones`. Hasta adaptar esa capa, deja `VITE_API_URL` vacío.

## Build de producción

```bash
npm run build        # genera app/frontend/dist/
npm run preview      # sirve el build en local para revisarlo
```

Si existe `app/frontend/dist/`, [app/backend/main.py](../backend/main.py) lo sirve en la raíz: [http://localhost:3000/](http://localhost:3000/). La imagen Docker copia `app/` al construirse. Por eso hay que ejecutar `npm run build` **antes** de `docker compose up --build -d --wait`. Si no, la plataforma no incluye la interfaz. `dist/` y `node_modules/` están en `.gitignore`.

## Estructura

```text
app/frontend/
  index.html, vite.config.js, package.json, .env.example
  public/                 logo.svg (y relieve.jpg opcional para el fondo del mapa)
  src/
    api/forecastApi.js    única capa que habla con el backend (mock o /api/v1)
    hooks/useForecast.js  estado: hora, capa, sector seleccionado, reproducción
    data/                 mock y sectores
    lib/                  índice, capas, tiempo, texto de aviso
    components/           TopBar, NavBar, Timeline, PriorityList, Legend
      map/                mapa, capas base, controles, brújula, tooltip
      panel/              ficha del sector, alertas, análisis, reportes, aviso
    styles/global.css
  piloto/                 primer piloto en HTML + muestra WRF (referencia)
  DESIGN_BRIEF.md         decisiones visuales
  PILOTO_FRONTEND.md      contrato de producto y criterios
  PROPUESTA_APP_WEB.md    conductas de la app y contrato schema_version 2
  TAREAS.md               reparto de tareas UI / backend
```

## Guías del equipo

Los cambios de interfaz siguen el [brief visual](DESIGN_BRIEF.md), el [contrato del piloto](PILOTO_FRONTEND.md), la [propuesta de interacción](PROPUESTA_APP_WEB.md) y el [tablero de tareas](TAREAS.md). La API está documentada en [CONTRATO_WEB.md](../backend/CONTRATO_WEB.md). El [piloto HTML](piloto/README.md) se conserva como referencia y se ejecuta con `node app/frontend/piloto/server.cjs`.

Mientras se muestre el mock, la interfaz debe rotularse como **datos de ejemplo**. El estado `live` solo se activa tras verificar la cadena GFS → pesos → variables → índice → interfaz.
