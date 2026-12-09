# Pulso de Ladera · frontend piloto

Pantalla exploratoria de condiciones meteorológicas en la Cordillera Blanca. La vista actual usa **WRF histórico de entrenamiento** y un índice propio ilustrativo. No muestra una emisión vigente, probabilidad de incendio ni una alerta oficial.

## Ejecutar

Desde la raíz del repositorio:

```powershell
node app/frontend/piloto/server.cjs
```

Abre [http://127.0.0.1:8765/](http://127.0.0.1:8765/). Solo requiere Node.js; no hay instalación de paquetes del frontend. Leaflet y las teselas de OpenStreetMap requieren Internet. Si la biblioteca no carga, queda la malla WRF local. Abrir `index.html` como archivo muestra el relieve sin pedir teselas OSM, porque esas teselas requieren una página HTTP con atribución visible.

## Qué muestra cada bloque

| Bloque | Función actual |
| --- | --- |
| Estado superior | Identifica la muestra WRF de junio de 2024, el modelo aún no conectado y la cobertura temporal. |
| Capas | Cambia el color de la misma malla entre índice de condiciones, humedad, temperatura y viento. La leyenda cambia con la capa. |
| Línea temporal y ▶ | Recorre 24 cortes cada 3 h, desde +0 hasta +69 h. Muestra hora local de Perú. Cada paso actualiza mapa, orden de localidades, ficha y punto del gráfico. |
| Mapa | OpenStreetMap como contexto geográfico, relieve WRF y color por celda. Se puede mover, acercar, seleccionar un poblado o tocar una celda para ver sus valores. |
| Localidades | Seis poblados ordenados por índice ilustrativo **en la hora seleccionada**; cada fila separa el valor actual del pico de la muestra. |
| Ficha y gráfico | Valores de la celda cercana al poblado, altitud y evolución del índice. Eje X: hora de Perú; eje Y: índice ilustrativo de 0 a 100. |
| Copiar y CSV | Exportan datos marcados como ejemplo. Comparación e histórico muestran qué información falta para activarlos. |

La muestra procede de `assets/demo_wrf.js`, con campos WRF del 8 al 10 de junio de 2024 UTC. Sus 24 cortes no son los 25 cortes necesarios para una emisión futura completa de +0 a +72 h. La malla visible está orientada al norte y se ubica con los ejes `wrf_lats` y `wrf_lons` de `static.npz` del reto; al sustituir los datos hay que volver a verificar esa orientación.

## Cómo contribuir al frontend

El [tablero de tareas](../TAREAS.md) reparte el primer trabajo de interfaz y las dependencias de datos entre diseño, frontend y los dos responsables de backend.

1. Ejecuta la pantalla y reproduce el problema o la tarea concreta. Conserva el estado **datos de ejemplo** mientras siga cargando `assets/demo_wrf.js`.
2. Revisa el [brief visual](../DESIGN_BRIEF.md), el [contrato y criterios](../PILOTO_FRONTEND.md) y la [propuesta de interacción](../PROPUESTA_APP_WEB.md). Para tareas del modelo y backend, sigue la [ruta completa del repositorio](../../../README.md#ruta-de-trabajo-para-contribuir).
3. Edita `index.html` para interacción y estilos, o `server.cjs` solo si cambia la forma de servir los archivos. Mantén la hora seleccionada como única fuente para mapa, lista, ficha y gráfico.
4. Prueba escritorio y móvil, teclado, zoom del mapa, cambio de capa y hora, selección de localidad, CSV y estado sin conexión. La persona usuaria debe distinguir el valor actual del pico histórico sin explicación oral.
5. Cuando backend entregue una emisión validada, integra el manifiesto de `schema_version: 2` y sus cuadros. Exige fecha UTC, unidades, geometría, estado y versión del modelo; muestra error o dato ausente si falta algo. Activa `live` solo tras verificar GFS → pesos finales → variables → índice → interfaz.

Para una publicación con tráfico real, se necesita un proveedor de teselas con capacidad y condiciones de uso adecuadas. La atribución de OpenStreetMap debe seguir visible.
