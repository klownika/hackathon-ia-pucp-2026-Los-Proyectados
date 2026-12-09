# Pulso de Ladera

**Pulso de Ladera** ayuda a las oficinas de Gestión del Riesgo de Desastres del Callejón de Huaylas (Áncash) a decidir **qué sector revisar primero y en qué horas** para prevenir incendios forestales en las próximas 72 horas. Toma el pronóstico global GFS (~27 km), lo baja a mapas de 3 km de humedad, temperatura y viento con nuestro modelo de la competencia, calcula un índice de condiciones favorables a la propagación y permite enviar el aviso a las comunidades por WhatsApp, SMS o radio.

El índice es **ilustrativo**: no predice igniciones, no es el FWI de SENAMHI y no constituye una alerta oficial. El detalle del modelo y del producto está en el [reporte del producto](REPORTE_PRODUCTO.md).

| | |
| --- | --- |
| **Equipo** | Los Proyectados: Jhon, Gaby, Stephen, Piero |
| **Video pitch** | **[completar: link]** |
| **Modelo** | U-Net + FiLM, ensamble de 14 semillas · LB público **0.51063** · validación temporal 0.467 |
| **Pesos** | **[completar: `models/` o link público de Drive / Hugging Face]** |
| **Notebook de entrega** | `train/submission_notebook.ipynb` **[pendiente: hoy está en `models/05_modelo_final/notebook_final.ipynb`]** |

Este repositorio participa en el Hackathon IA PUCP 2026. Si una indicación de aquí contradice las bases o la guía del participante, prevalecen esos documentos.

## Cómo ejecutar

Requisitos: [Docker Desktop](https://www.docker.com/products/docker-desktop/) con Docker Compose y Node.js 18 o superior. Todos los comandos son de PowerShell y parten de la raíz del repositorio.

**a) Todo con Docker: app + API en un puerto.** La plataforma sirve `app/frontend/dist/` si existe, así que primero se compila la app apuntando a la API:

```powershell
cd app/frontend
Copy-Item .env.example .env    # VITE_API_URL=/api/v1
npm install
npm run build
cd ../..
docker compose up --build -d --wait
```

Abre [http://localhost:3000](http://localhost:3000) para la app y [http://localhost:3000/docs](http://localhost:3000/docs) para Swagger. La primera emisión tarda unos segundos: la app muestra «Preparando la primera emisión» y reintenta sola. Si cambias el frontend, repite `npm run build` y `docker compose up --build -d --wait`.

**b) Desarrollo del frontend contra el backend real.**

```powershell
docker compose up --build -d --wait
cd app/frontend
Copy-Item .env.example .env    # VITE_API_URL=/api/v1
npm install
npm run dev
```

Abre [http://localhost:5173](http://localhost:5173). Vite redirige `/api` y `/health` a `http://localhost:3000`.

**c) Solo frontend con datos mock, sin backend.**

```powershell
cd app/frontend
npm install
npm run dev
```

Sin `.env`, o con `VITE_API_URL` vacío, la app usa los datos de `src/data/` y muestra el distintivo **DATOS MOCK**.

**Modo demo y modo live.** Por defecto, Compose arranca en `PLATFORM_MODE=demo`: el modelo procesa una entrada GFS sintética y la app muestra **DATOS ILUSTRATIVOS (GFS sintético)**. El modo `live` descarga GFS real y requiere los pesos entrenados en `models/`. Variables, rutas y errores están en el [contrato web](app/backend/CONTRATO_WEB.md).

Para detener todo: `docker compose down`. Para ver qué pasa: `docker compose ps` y `docker compose logs --tail=50`.

### Dónde está cada cosa

| Parte | Carpeta | Documentación |
| --- | --- | --- |
| Modelo de competencia | `models/05_modelo_final/`, `train/` | [README del modelo final](models/05_modelo_final/README.md) |
| Servicio del modelo (superresolución e índice, `:8002`) | `app/modelo_api/` | [CONTRATO_API.md](app/modelo_api/CONTRATO_API.md), [metodología del índice](app/modelo_api/METODOLOGIA_INDICE.md) |
| Backend de la plataforma (FastAPI + SQLite, `:3000`) | `app/backend/` | [CONTRATO_WEB.md](app/backend/CONTRATO_WEB.md) |
| App web (React + Vite) | `app/frontend/` | [README del frontend](app/frontend/README.md) |
| Piloto HTML (referencia histórica) | `app/frontend/piloto/` | [README del piloto](app/frontend/piloto/README.md) |

## Estado del proyecto

| Componente | Estado actual | Siguiente paso |
| --- | --- | --- |
| Modelo de competencia | El [notebook final](models/05_modelo_final/notebook_final.ipynb) y sus decisiones están documentados en [models/05_modelo_final/README.md](models/05_modelo_final/README.md). | Dejar el notebook de entrega reproducible en `train/submission_notebook.ipynb` y exportar los pesos finales. |
| Datos | Los archivos oficiales se descargan de Kaggle; no están versionados. | Verificar forma, unidades, tiempos UTC y orientación de las dos grillas. |
| Producto web | La [app React](app/frontend/README.md) consume `/api/v1` del [backend de plataforma](app/backend/CONTRATO_WEB.md): 25 plazos de 0 a 72 h, mapa satelital o topográfico con el campo de 70 × 35, capas, zonas, ficha, gráfico y aviso a comunidades. En modo `demo` usa GFS sintético. | Activar `live` con los pesos finales y conectar las piezas marcadas «pendiente»: comparación con GFS, FIRMS y acciones. |
| Ingesta GFS | Existe [app/gfs_forecast.py](app/gfs_forecast.py), usada por la plataforma en modo `live`. | Validar sus ventanas, variables y normalización frente al notebook final. |
| Comparación e histórico | La interfaz los muestra como pendientes. | Habilitar solo con emisiones y observaciones verificables. |
| Piloto HTML | Referencia histórica en [app/frontend/piloto/](app/frontend/piloto/README.md), con 24 cortes WRF de entrenamiento. Se abre con `node app/frontend/piloto/server.cjs` en `http://127.0.0.1:8765/`. | Ninguno; no es la interfaz principal. |

**En modo demo, la app muestra datos ilustrativos, no una predicción vigente.** El estado `live` solo es válido cuando el modelo carga los pesos finales y la emisión pasa la validación del backend.

## Datos y convenciones que no se deben perder

Descarga la data oficial desde Kaggle y colócala en `data/` siguiendo [data/README.md](data/README.md). Deben existir `train.npz`, `test.npz`, `static.npz` y `sample_submission.csv`. Los archivos pesados y las claves están excluidos de Git.

- Entrada GFS: `(horas, 17, 13, 4)`; objetivo WRF: `(horas, 70, 35, 4)`. Variables en orden RH (%), T (K), U (m/s), V (m/s).
- Los tiempos `YYYYMMDDHH` son UTC. La interfaz convierte a la hora de Perú.
- GFS tiene la fila 0 al norte; WRF y DEM tienen la fila 0 al sur. Verifica el giro de la malla al exportar imágenes.
- Entrenamiento y submission usan solo la data permitida por las bases. GFS actual y otras fuentes pueden enriquecer el producto, sin alterar la data de entrenamiento.
- La validación del modelo debe separar periodos temporales. No uses una partición aleatoria de horas vecinas.

## Ruta de trabajo para contribuir

Cada etapa produce una entrega revisable. Diseño puede avanzar sobre la demo mientras los dos responsables de backend trabajan en paralelo; la integración depende de que coincidan las unidades, las horas y la geometría.

| Paso | Responsable principal | Entrega y criterio para cerrar |
| --- | --- | --- |
| **1. Preparar el entorno** | Cualquiera | Clonar el repositorio, crear una rama, levantar la app según [Cómo ejecutar](#cómo-ejecutar) y leer este README, [la propuesta web](app/frontend/PROPUESTA_APP_WEB.md) y [el contrato del piloto](app/frontend/PILOTO_FRONTEND.md). Registrar el problema concreto antes de editar. |
| **2. Verificar la data oficial** | Backend de modelo | Descargar los cuatro archivos de Kaggle; comprobar formas, variables, coordenadas y UTC sin subirlos a Git. Dejar un comando o notebook que repita esos controles. |
| **3. Reproducir el modelo final** | Backend de modelo | Ejecutar `models/05_modelo_final/notebook_final.ipynb` en Kaggle con GPU y documentar métricas, semillas, artefactos y submission. Preparar `train/submission_notebook.ipynb` para la entrega exigida. |
| **4. Exportar inferencia** | Backend de modelo | Guardar pesos y crear una función que cargue esos mismos pesos y convierta una ventana GFS en RH, T, U y V sobre 70 × 35. Probar forma, unidades, finitud y reproducción de una muestra. El ejemplo de `app/ejemplo_producto.py` todavía usa `predecir()` de relleno. |
| **5. Preparar emisiones GFS** | Backend de producto | Revisar `app/gfs_forecast.py` contra el preprocesamiento real del paso 4; cachear la descarga y producir horas UTC alineadas. No asumir que la ventana corta del ejemplo reproduce los lags y agregados del modelo final. |
| **6. Publicar cuadros para la web** | Backend de producto + modelo | Definir un manifiesto por emisión según [PROPUESTA_APP_WEB.md](app/frontend/PROPUESTA_APP_WEB.md): estado, fuente, versión, hora de emisión, 25 cuadros de +0 a +72 h cada 3 h, grilla, unidades y coordenadas. Documentar el cálculo del índice propio y los errores o datos faltantes. |
| **7. Conectar y pulir la interfaz** | Diseño + frontend | Hecho: la app React consume la salida del paso 6 por `/api/v1`. Conservar la hora única para mapa, lista, ficha y gráfico; añadir estados de carga/error, revisar móvil, teclado, contraste y textos con una persona usuaria. |
| **8. Validar el producto completo** | Todo el equipo | Seguir una emisión real desde GFS hasta una celda y un CSV; comprobar horas, orientación y valores. Comparar GFS interpolado y modelo con el mismo índice solo cuando existan ambos. No activar el modo histórico con una predicción reconstruida después del evento. |
| **9. Preparar la entrega** | Coordinación + equipo | Completar `REPORTE_PRODUCTO.md`, documentación de ejecución, notebook reproducible, pesos o enlace público, video pitch, integrantes y limitaciones. Confirmar todos los requisitos con las bases antes de enviar. |

### Primer cambio recomendado

1. Ejecuta la demo y reproduce una duda específica del usuario.
2. Crea una rama: `git switch -c feature/descripcion-corta`.
3. Edita el archivo dueño del cambio y actualiza el README o contrato si cambia el comportamiento.
4. Comprueba el flujo afectado. En frontend, verifica hora, mapa, lista, ficha y móvil; en backend, forma, unidades, fechas y casos sin datos.
5. Abre un pull request pequeño con el problema, el cambio, cómo se probó y cualquier límite pendiente. No incluyas `data/*.npz`, caché, claves ni salidas voluminosas.

## Mapa del repositorio

```text
data/                         Descargas oficiales de Kaggle; fuera de Git
train/                        Starter y notebook de entrega pendiente
models/05_modelo_final/       Notebook y explicación del modelo final
app/gfs_forecast.py           Ejemplo de ingesta GFS para el producto
app/ejemplo_producto.py       Ejemplo de producto; inferencia de relleno
app/backend/                  API de plataforma (FastAPI, SQLite); ver CONTRATO_WEB.md
app/modelo_api/               Servicio del modelo (superresolución e índice)
app/frontend/                 App web React + Vite (interfaz principal)
app/frontend/piloto/          Piloto HTML original (referencia histórica)
app/frontend/*.md             Guías de diseño y plan original del piloto
compose.yaml, Dockerfile      Servicios modelo (:8002) y plataforma (:3000)
REPORTE_PRODUCTO.md           Reporte del producto
```

Las [decisiones visuales](app/frontend/DESIGN_BRIEF.md) y el [contrato del piloto](app/frontend/PILOTO_FRONTEND.md) orientan los cambios de interfaz. El [README del modelo final](models/05_modelo_final/README.md) orienta inferencia y reproducción. La data de competencia no se sube a este repositorio.
