# Pulso de Ladera · Piloto de frontend y contrato de producto

> **Nota (8-dic-2026):** este documento describe el piloto HTML y el plan original. La implementación vigente es la app React conectada a `/api/v1`; ver [app/frontend/README.md](README.md). El piloto queda en [piloto/](piloto/README.md).

**Hackathon IA PUCP 2026 · Los Proyectados · entrega 8 de diciembre, 23:59 (Lima)**

Este documento convierte la propuesta de producto en pantallas, datos y tareas verificables. El usuario inicial es un guardaparque o responsable municipal de prevención dentro del dominio del modelo. Su pregunta es: **«¿qué zonas debo revisar primero, en qué periodo y con qué evidencia?»**. La plataforma muestra condiciones que pueden favorecer la propagación; no predice una ignición ni emite una alerta oficial.

## 1. Posicionamiento frente a lo existente

| Plataforma | Funciones comprobadas | Cómo la usamos |
| --- | --- | --- |
| [SENAMHI](https://www.gob.pe/institucion/senamhi/pages/9409-conocer-areas-mas-probables-donde-se-podrian-expandir-incendios-forestales) | FWI nacional hasta diez días, variables meteorológicas y productos complementarios. | Referencia oficial enlazada con su fecha, escala y nombre propios. |
| [SERFOR](https://www.gob.pe/institucion/serfor/noticias/1388745-serfor-optimiza-la-deteccion-y-respuesta-ante-incendios-forestales-con-plataforma-de-monitoreo-a-nivel-nacional) | Focos, alertas distritales preventivas, estados de eventos y ranking de distritos. | Contexto de prevención y de incidentes; no duplicamos sus estados. |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/alerts/) | Mapa, archivos y alertas configurables por área. | Observaciones históricas imperfectas para evaluar, no verdad absoluta de ignición. |

**Hipótesis de valor del piloto:** unir pronóstico del modelo a 3 km, orden de atención local, hora crítica, explicación de variables y procedencia en un flujo corto para el usuario. Es una hipótesis que debe validarse; no afirmamos que las otras plataformas carezcan de estas funciones sin inspección completa.

## 2. Pantalla inicial y flujo del usuario

1. **Estado de datos, siempre visible:** «demo ilustrativa», «emisión real» o «replay verificado», fecha de emisión GFS, hora local de Perú, fuente, horizonte y versión del modelo. Si falta una pieza, mostrar error o «sin dato», nunca un mapa con aspecto de pronóstico vigente.
2. **Mapa del dominio:** borde de la malla 70 × 35, leyenda con color + texto, selección de celdas o zonas, selector de temperatura, humedad, viento e índice de condiciones. Al acercarse al borde se indica que no hay predicción fuera del dominio. Las zonas geográficas solo se nombran cuando sus polígonos y coordenadas estén verificados.
3. **Línea temporal objetivo 0–72 h:** pasos de tres horas para una emisión real, botón de reproducción y marcador del periodo de mayor atención. La demo actual contiene 24 cortes WRF de +0 a +69 h; una emisión completa de +0 a +72 h necesita 25. Los datos de competencia son horarios, pero la métrica reportada evalúa pasos de tres horas; cualquier afirmación de precisión entre esos pasos requiere validación propia.
4. **Lista de seis poblados para revisar en la demo:** nivel, índice y variables a la hora elegida, más el pico de la muestra. El usuario puede seleccionar un poblado, centrarlo en el mapa y consultar la ficha de su celda. La lista es priorización de revisión, no probabilidad de incendio. Elementos expuestos y estado de cobertura son trabajo futuro, sujeto a fuentes verificadas.
5. **Ficha explicativa:** serie temporal de variables, contribución al nivel, fuentes y limitaciones. Acciones del piloto: «copiar resumen para revisión» y «descargar tabla». El texto no recomienda cuándo hacer quemas; [SERFOR promueve alternativas para no quemar rastrojos](https://www.gob.pe/institucion/serfor/noticias/1024827-por-que-son-importantes-las-alternativas-para-no-quemar-residuos-de-las-cosechas).
6. **Comparador del modelo:** alternar GFS interpolado y salida GFS→WRF usando el mismo índice/umbrales. Mostrar diferencia únicamente cuando ambos datos reales de la misma emisión estén disponibles. La demo con WRF histórico se etiqueta como tal en todos los paneles.
7. **Referencias oficiales:** abrir SENAMHI, SERFOR y la fuente de capas externas; indicar su escala y actualización. No mezclar el FWI oficial con los niveles propios como si fueran la misma métrica.

La vista para público general puede simplificar las variables y enlaces en una segunda fase. En el MVP se prioriza la vista de trabajo para quien decide vigilancia.

## 3. Modo histórico para el pitch

El incendio de **Llanganuco, octubre de 2026** está [documentado por SERNANP](https://www.gob.pe/institucion/sernanp/noticias/1427812-incendios-forestales-en-anp-informacion-en-tiempo-real). Solo se activará un replay de ese caso cuando existan emisión GFS anterior al evento, coordenadas del área y detecciones posteriores verificadas. [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) sirve para emisiones por fecha; una serie meteorológica histórica continua no demuestra una predicción emitida con anticipación.

En la interfaz, «HISTÓRICO · emisión de AAAA-MM-DD HH UTC» debe ser visible. Los focos posteriores de FIRMS aparecen después de mover el tiempo o pulsar «mostrar observaciones», para evitar revelar el resultado mientras se presenta la predicción. Si el replay no está completo para la entrega, se muestra como función pendiente, no como éxito del modelo.

## 4. Contrato de datos para frontend

La [propuesta de aplicación web](PROPUESTA_APP_WEB.md) define el contrato vigente, `schema_version: 2`: un manifiesto por emisión con una secuencia de cuadros, cada uno con hora válida, grilla y prioridades. Para 0–72 h en pasos de 3 h se requieren 25 cuadros. Un JSON de una sola hora o una imagen WRF fija solo sirve para una maqueta; no habilita play.

**Reglas del contrato:** `status=demo` exige distintivo «DATOS ILUSTRATIVOS»; `status=live` exige pesos finales realmente cargados y emisión vigente; `status=historical` exige fecha de emisión archivada. El frontend no infiere geografía desde nombres ni fabrica valores cuando falta una variable. Los niveles y umbrales del índice se documentan junto con el backend.

## 5. Backend que habilita el piloto

1. Reproducir **el mismo modelo y pesos finales de Kaggle** y exportar los artefactos requeridos. El repositorio de entrega todavía no incluye pesos ni `static.npz`; el ejemplo existente interpola como placeholder.
2. Ingerir GFS con grilla, variables, unidades y horarios compatibles con el entrenamiento. El notebook final usa lags y agregados de hasta **168 h** y pasos futuros; `t−24…t+72` por sí solo no reproduce ese contexto. Verificar exactamente la ventana y el posproceso en el código final antes de exponer un pronóstico real.
3. Producir temperatura, humedad, U y V en la malla WRF; calcular velocidad de viento e índice transparente de condiciones. Lluvia externa, si se usa, conserva su propia fuente y resolución. No llamar FWI al índice propio.
4. Emitir JSON/GeoJSON validado, caché por emisión y estados de error. El frontend debe distinguir emisiones caducadas, datos faltantes, dominio no cubierto y fallas de inferencia.
5. Para el comparador, generar GFS interpolado y modelo con **el mismo índice y umbrales**; almacenar las diferencias como evidencia, no como decoración visual.

## 6. Reparto de trabajo

| Rol | Entrega prioritaria | Criterio de aceptación |
| --- | --- | --- |
| Backend / modelo | Pesos, preprocesamiento, inferencia, posproceso y metadatos de versión. | Una emisión real produce la malla esperada y es reproducible. |
| Backend / producto | Ingesta/caché GFS, índice, zonas, fuentes externas y JSON. | El contrato valida y distingue demo, real y error. |
| Diseño / frontend | Mapa navegable, jerarquía visual, línea temporal, prioridades, ficha, gráfico con ejes, móvil y estados. | Una persona identifica hora, lugar, índice, variables y origen de los datos sin explicación oral. |
| Coordinación / pitch | Usuario, prueba de valor, fuentes, guion y entregables. | Cada afirmación del video tiene evidencia o se marca como hipótesis. |
| Revisión de ciencia de datos (agente de apoyo) | Métricas, ablation, fecha de emisión y límites de FIRMS. | Ninguna cifra sin cálculo reproducible. |
| Revisión de producto/startup (agente de apoyo) | Competidores, nombre, propuesta de valor y prueba con usuario. | No atribuir a terceros carencias que no se verificaron. |

### Siguiente iteración de diseño

1. **Diseñadora + frontend:** revisar la pantalla a 1440, 768 y 390 px. Afinar tamaño de mapa, espaciado, tipografía, contraste y posición de leyenda/controles. Probar selección en mapa y lista con teclado y tacto.
2. **Backend / producto:** entregar cada cuadro con `valid_at_utc`, límites geográficos, orientación de filas/columnas, variables y procedencia. La misma hora debe alimentar mapa, ranking y ficha.
3. **Backend / modelo:** producir la secuencia real de 25 tiempos (+0 a +72 h) y pruebas de correspondencia entre celdas, coordenadas y localidades. La demo histórica de 24 tiempos sigue marcada como tal.
4. **Coordinación:** pedir a un guardaparque o responsable local que responda con la pantalla: «¿qué revisarías primero, cuándo y por qué?». Registrar dudas concretas antes de agregar funciones nuevas.

## 7. Orden de implementación y definición de terminado

**Primero:** diseño con JSON de ejemplo claramente marcado como demo; backend modelo exporta pesos y reproduce inferencia. **Luego:** conectar una emisión real, revisar el resultado y habilitar `status=live`. **Después:** comparador, capas de exposición y replay histórico únicamente si los datos están completos.

El piloto se considera listo para la entrega si abre sin claves, muestra una emisión real producida por los pesos finales, permite seguir el camino GFS → modelo → índice → zona priorizada, informa fuentes y límites, y ofrece instrucciones reproducibles. La demostración visual por sí sola no cumple el uso sustantivo del modelo exigido por la guía.
