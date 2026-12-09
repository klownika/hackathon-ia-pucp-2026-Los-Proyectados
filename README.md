# Pulso de Ladera

Piloto para explorar condiciones meteorológicas en la Cordillera Blanca sobre una malla de aproximadamente 3 km. Está pensado para equipos locales de prevención que necesitan ver cómo cambian la humedad, la temperatura y el viento en el territorio. El índice de condiciones es **ilustrativo**: no predice igniciones, no es el FWI de SENAMHI y no constituye una alerta oficial.

Este repositorio participa en el Hackathon IA PUCP 2026. Si una indicación de aquí contradice las bases o la guía del participante, prevalecen esos documentos.

## Estado del proyecto

| Componente | Estado actual | Siguiente paso |
| --- | --- | --- |
| Modelo de competencia | El [notebook final](models/05_modelo_final/notebook_final.ipynb) y sus decisiones están documentados en [models/05_modelo_final/README.md](models/05_modelo_final/README.md). | Dejar el notebook de entrega reproducible en `train/submission_notebook.ipynb` y exportar los pesos finales. |
| Datos | Los archivos oficiales se descargan de Kaggle; no están versionados. | Verificar forma, unidades, tiempos UTC y orientación de las dos grillas. |
| Producto web | [Frontend React + Vite](app/frontend/README.md) con mapa, línea temporal, capas, prioridades y panel de sector sobre datos mock. [Backend de plataforma](app/backend/CONTRATO_WEB.md) con API `/api/v1`, SQLite y Docker. El [piloto HTML](app/frontend/piloto/README.md) se conserva como referencia. | Conectar `forecastApi.js` a `/api/v1` y luego a una emisión GFS real procesada por los mismos pesos finales. |
| Ingesta GFS | Existe [app/gfs_forecast.py](app/gfs_forecast.py), creado como ejemplo. | Adaptar y validar sus ventanas, variables y normalización frente al notebook final. |
| Comparación e histórico | La interfaz muestra el estado pendiente. | Habilitar solo con emisiones y observaciones verificables. |

**La pantalla actual es una demostración histórica, no una predicción vigente.** No hay pesos exportados en `models/` ni una cadena completa GFS → modelo → interfaz en este checkout.

## Ejecutar la plataforma

Desde la raíz del repositorio, levanta el modelo (`:8002`) y la plataforma (`:3000`):

```powershell
docker compose up --build -d --wait
```

La API queda en [http://localhost:3000/api/v1/status](http://localhost:3000/api/v1/status) y Swagger en [http://localhost:3000/docs](http://localhost:3000/docs). El [contrato web](app/backend/CONTRATO_WEB.md) describe rutas y variables.

Para el frontend React, con Node.js instalado:

```powershell
cd app/frontend
npm install
npm run dev
```

Abre [http://localhost:5173/](http://localhost:5173/). Por defecto usa datos mock; el [README del frontend](app/frontend/README.md) explica cómo conectarlo al backend y cómo generar el build que sirve la plataforma.

## Abrir el piloto HTML

Desde la raíz del repositorio, con Node.js instalado:

```powershell
node app/frontend/piloto/server.cjs
```

Abre [http://127.0.0.1:8765/](http://127.0.0.1:8765/). El servidor solo escucha en `127.0.0.1`. Leaflet y las teselas de OpenStreetMap requieren Internet; la malla WRF local sirve de respaldo. El [README del piloto](app/frontend/piloto/README.md) explica controles, datos y límites.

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
| **1. Preparar el entorno** | Cualquiera | Clonar el repositorio, crear una rama, abrir la demo y leer este README, [la propuesta web](app/frontend/PROPUESTA_APP_WEB.md) y [el contrato del piloto](app/frontend/PILOTO_FRONTEND.md). Registrar el problema concreto antes de editar. |
| **2. Verificar la data oficial** | Backend de modelo | Descargar los cuatro archivos de Kaggle; comprobar formas, variables, coordenadas y UTC sin subirlos a Git. Dejar un comando o notebook que repita esos controles. |
| **3. Reproducir el modelo final** | Backend de modelo | Ejecutar `models/05_modelo_final/notebook_final.ipynb` en Kaggle con GPU y documentar métricas, semillas, artefactos y submission. Preparar `train/submission_notebook.ipynb` para la entrega exigida. |
| **4. Exportar inferencia** | Backend de modelo | Guardar pesos y crear una función que cargue esos mismos pesos y convierta una ventana GFS en RH, T, U y V sobre 70 × 35. Probar forma, unidades, finitud y reproducción de una muestra. El ejemplo de `app/ejemplo_producto.py` todavía usa `predecir()` de relleno. |
| **5. Preparar emisiones GFS** | Backend de producto | Revisar `app/gfs_forecast.py` contra el preprocesamiento real del paso 4; cachear la descarga y producir horas UTC alineadas. No asumir que la ventana corta del ejemplo reproduce los lags y agregados del modelo final. |
| **6. Publicar cuadros para la web** | Backend de producto + modelo | Definir un manifiesto por emisión según [PROPUESTA_APP_WEB.md](app/frontend/PROPUESTA_APP_WEB.md): estado, fuente, versión, hora de emisión, 25 cuadros de +0 a +72 h cada 3 h, grilla, unidades y coordenadas. Documentar el cálculo del índice propio y los errores o datos faltantes. |
| **7. Conectar y pulir la interfaz** | Diseño + frontend | Sustituir `assets/demo_wrf.js` por la salida del paso 6. Conservar la hora única para mapa, lista, ficha y gráfico; añadir estados de carga/error, revisar móvil, teclado, contraste y textos con una persona usuaria. |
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
app/frontend/src/             Frontend React + Vite
app/frontend/README.md        Cómo ejecutar y conectar el frontend
app/frontend/piloto/          Piloto HTML original y su muestra WRF histórica
app/frontend/PILOTO_FRONTEND.md
app/frontend/PROPUESTA_APP_WEB.md
REPORTE_PRODUCTO.md           Reporte del producto
```

Las [decisiones visuales](app/frontend/DESIGN_BRIEF.md) y el [contrato del piloto](app/frontend/PILOTO_FRONTEND.md) orientan los cambios de interfaz. El [README del modelo final](models/05_modelo_final/README.md) orienta inferencia y reproducción. La data de competencia no se sube a este repositorio.
