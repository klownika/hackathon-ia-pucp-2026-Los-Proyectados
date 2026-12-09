# Propuesta de aplicación web · Pulso de Ladera

> **Nota (8-dic-2026):** este documento describe el piloto HTML y el plan original. La implementación vigente es la app React conectada a `/api/v1`; ver [app/frontend/README.md](README.md). El piloto queda en [piloto/](piloto/README.md).

**Decisión de diseño:** conservar la jerarquía visual de la maqueta de Claude como referencia: mapa grande a la izquierda; titular, tiempo, prioridades y ficha a la derecha. La maqueta local `pucp/diseno/vigia_blanca_maqueta.html` contiene una imagen y controles dibujados, sin JavaScript ni botones reales. Este documento define las conductas que la convierten en una aplicación.

## 1. La tarea del usuario

Un guardaparque o responsable municipal abre la web para responder: **¿qué zona conviene revisar primero, durante qué periodo y por qué?** La interfaz muestra condiciones meteorológicas favorables a la propagación, con fuente y fecha. No anuncia que ocurrirá un incendio ni recomienda una hora para hacer quemas.

### Pantalla principal

```text
┌─ Marca · estado de datos · emisión y hora local · fuentes ──────────────────────┐
│ MAPA GEOGRÁFICO        │ Resumen que cambia con la hora y zona seleccionadas   │
│ malla y dominio        ├─────────────────────────────────────────────────────────┤
│ relieve, localidades   │ ▶  barra temporal 0–72 h · cada paso cambia la emisión │
│ clic en celda o zona   ├───────────────────────────┬─────────────────────────────┤
│ leyenda y capas        │ Cinco zonas para revisar │ Ficha de la zona elegida    │
│                       │ hora pico + motivo        │ serie, variables, fuentes  │
└───────────────────────┴───────────────────────────┴─────────────────────────────┘
  SENAMHI · SERFOR · límites del modelo · versión y método del índice
```

El titular deja de ser una frase fija del pitch. Al cambiar hora o zona, resume el **dato visible**: «En la zona seleccionada, el periodo de mayor atención es de 15:00 a 18:00 por humedad baja y viento elevado». En modo demo usa «Zona A» y lleva el distintivo **DATOS ILUSTRATIVOS**. Los nombres reales aparecen solo con geometría y valores verificados.

## 2. Comportamiento de cada control

| Acción | Qué cambia en pantalla | Condición de disponibilidad |
| --- | --- | --- |
| **Play / pausa** | Avanza por los tiempos disponibles de la emisión, actualiza raster o celdas del mapa, titular, nivel, ranking, marcador temporal y ficha. Se detiene al final; una selección manual lo pausa. | Se habilita solo con al menos dos cuadros distintos de una misma emisión. Un único PNG no activa play. |
| **Arrastrar la línea temporal** | Salta a un `valid_at_utc` real; muestra hora Perú y horizonte `T+N`. | Pasos de 3 h para el MVP, consistentes con los tiempos evaluados en la competencia. |
| **Clic en mapa o ranking** | Selecciona una zona, la centra/resalta, abre su ficha y conserva la hora elegida. | Celda dentro de la malla y coordenadas conocidas. |
| **Cambiar capa** | Recolorea la misma malla con índice, humedad, temperatura o viento; cambia leyenda y unidades. | Capa disponible para ese cuadro. |
| **Comparar con GFS** | Dos mapas sincronizados, misma emisión, hora, grilla de presentación e índice/umbrales; una ficha explica diferencias. | El backend entrega ambos resultados. No se pinta una «mejora» inventada. |
| **Histórico** | Selecciona emisión pasada y la reproduce como habría estado disponible entonces. Observaciones FIRMS posteriores se revelan aparte. | Emisión archivada, ubicación y observaciones verificadas. |
| **Copiar resumen** | Copia zona, periodo, variables, fecha, fuente y una frase de prevención para revisión humana. | Datos reales o texto marcado como demo; no envía mensajes automáticamente. |

La barra horaria de Claude se convierte en un control real: botón con estado reproducir/pausar, elemento `<input type="range">` o 25 botones accesibles, foco de teclado y etiqueta de tiempo que actualiza `aria-valuetext`. El movimiento respeta `prefers-reduced-motion`. No usamos una transición de color sobre una imagen fija para simular datos nuevos.

## 3. Datos que hacen posible el play

**Una emisión debe contener una secuencia, no una captura.** Para 0–72 h con paso de 3 h hay **25 cuadros**. Cada cuadro tiene hora válida, índice por las 70 × 35 celdas y variables o referencias a su archivo. La misma hora alimenta mapa, tabla y ficha; no se mezclan cuadros de emisiones distintas.

```json
{
  "schema_version": "2",
  "status": "demo",
  "issued_at_utc": "2026-07-01T00:00:00Z",
  "model_version": "pendiente",
  "step_hours": 3,
  "domain": { "rows": 70, "cols": 35, "geometry_url": null },
  "frames": [
    {
      "lead_hours": 0,
      "valid_at_utc": "2026-07-01T00:00:00Z",
      "grid_url": "frames/000.json",
      "zones_url": "frames/000-zones.json",
      "baseline_grid_url": null
    }
  ]
}
```

El backend publica la lista completa de tiempos y un archivo por cuadro. `grid_url` contiene valores o clases por celda y `zones_url` las cinco prioridades y la serie temporal de cada zona. El frontend valida longitud de grilla, unidades, fechas y `status` antes de mostrarla. Una entrega por archivos estáticos permite una demo sin servidor de inferencia durante la presentación; el proceso que los generó debe usar los pesos finales y estar documentado. El mapa necesita las coordenadas de `static.npz`; si la malla es curvilínea, no debe estirarse como un rectángulo por simple `ImageOverlay`. [Leaflet documenta superposición de imágenes con límites](https://leafletjs.com/examples/overlays/), útil solo si el registro espacial corresponde.

## 4. Estados de producto

| Estado | Interfaz |
| --- | --- |
| **Demo** | Banner persistente «datos ilustrativos». Play funciona sobre cuadros de ejemplo; exportaciones dicen demo. |
| **Emisión real** | Muestra fecha GFS, pesos/versión, hora válida, última actualización y cobertura. Solo se activa después de verificar la cadena GFS → modelo → índice. |
| **Histórico verificado** | Banner «histórico» con fecha de emisión; las observaciones posteriores se revelan por separado. |
| **Cargando** | Conserva estructura y muestra progreso por cuadro sin usar valores viejos como actuales. |
| **Caducado, incompleto o fuera del dominio** | Explica cuál dato falta, su última fecha válida y cómo volver a una emisión disponible. Play y conclusiones se deshabilitan cuando faltan cuadros. |

## 5. Dirección visual y contenido

Tomamos de Claude **el mapa vertical, el resumen concreto, las tiras de tiempo y la ficha compacta**. Quitamos los textos que aconsejan una «ventana segura» para quemar, las comparaciones simplificadas con SENAMHI/SERFOR y los controles sin acción. La imagen WRF del 8 de junio de 2024 es una referencia visual de entrenamiento, no un pronóstico emitido por el modelo; no debe llevar el rótulo «emisión GFS» hasta que la inferencia haya ocurrido.

El mapa es geográfico cuando hay coordenadas; la lista conserva la información si el mapa tarda o no se distingue el color. En escritorio, mapa y ficha se ven juntos. En móvil, **resumen y prioridades aparecen antes del mapa**, con la ficha como panel accesible. Colores y tamaños siguen el [brief visual](DESIGN_BRIEF.md), pero el diseño se evalúa por la tarea que permite completar, no por parecido a una diapositiva.

## 6. Reparto y criterio de terminado

| Responsable | Trabajo |
| --- | --- |
| Backend / modelo | Exportar pesos, reproducir preprocesamiento completo e inferencia de 25 tiempos; comprobar unidades, orientación de grilla y posproceso. |
| Backend / producto | Crear manifiesto por emisión, cuadros, zonas, índice, caché y estados de error; generar baseline GFS solo para comparar con el mismo método. |
| Diseño / frontend | Implementar layout de Claude como componentes, mapa, timeline funcional, ranking/ficha sincronizados, responsive y accesibilidad. |
| Producto + ciencia de datos | Revisar textos, fuentes, límites y un caso de uso con usuario; validar cualquier afirmación de mejora. |

**Demo aceptable:** abrir una emisión con 25 tiempos; pulsar play y observar cambios reales en mapa, ranking, titular y ficha; pausar y seleccionar una zona; abrir fuentes y límites; reiniciar la página y recuperar un estado legible. Si solo existe la imagen WRF de muestra, la página debe llamarse **maqueta**, con play deshabilitado. La entrega para la rúbrica exige además la cadena real con los pesos del modelo de Kaggle.
