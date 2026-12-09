# Brief de diseño · Pulso de Ladera

> **Nota (8-dic-2026):** este documento describe el piloto HTML y el plan original. La implementación vigente es la app React conectada a `/api/v1`; ver [app/frontend/README.md](README.md). El piloto queda en [piloto/](piloto/README.md).

Este brief adapta al proyecto la [guía `frontend-design` de Anthropic](https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md) y contrasta detalles de interacción con [Web Interface Guidelines de Vercel](https://github.com/vercel-labs/web-interface-guidelines). No sustituye el criterio de la persona de diseño ni afirma que exista un diseño oficial de las plataformas consultadas.

## Prompt para iterar el frontend

> Diseña una herramienta de trabajo para un guardaparque o responsable municipal de prevención en la Cordillera Blanca. Su decisión principal es qué zona revisar primero, en qué periodo y por qué. El producto proyectado usa un modelo que transforma GFS en campos de temperatura, humedad y viento sobre una malla de 3 km; la interfaz actual demuestra la interacción con 24 cortes WRF históricos del entrenamiento, sin pronóstico vigente. Diseña para lectura rápida en escritorio y móvil, con mapa y tiempo como elemento principal y una lista textual equivalente.
>
> La identidad nace de una carta topográfica y de un tablero de campo: líneas de relieve, grilla de cobertura, azul mineral y acentos de atención. Usa un máximo de dos familias tipográficas y una escala intencional. Cada borde, leyenda y color debe comunicar dato, selección o límite. Evita el hero SaaS con números gigantes, gradientes morados, tarjetas idénticas, sombras decorativas, etiquetas en mayúsculas sobre cada bloque y animaciones de entrada sin función.
>
> La pantalla debe dejar visibles el estado de los datos (demo, emisión real, histórico, sin dato), la fecha de emisión cuando exista, el dominio del modelo, la hora local, el nivel con texto además del color, las variables que explican la prioridad y la fuente oficial que sirve de referencia. No presentes datos inventados como pronóstico, no llames FWI al índice propio y no recomiendes horarios para quemar. El modo histórico solo puede indicar anticipación si usa una emisión GFS anterior al evento.
>
> Entrega primero un sistema breve de color, tipografía y composición; revisa qué decisiones serían genéricas para cualquier dashboard y cámbialas por decisiones propias de este territorio y usuario. Luego implementa la pantalla, inspecciónala a 1440, 768 y 390 px, prueba teclado, estados vacíos, enlaces, CSV/copia y movimiento reducido. Conserva una sola pieza visual protagonista: el mapa temporal.

## Sistema aplicado en el prototipo

| Función | Valor | Motivo |
| --- | --- | --- |
| Tinta y barra superior | `#18313A` | Alto contraste y lectura técnica. |
| Papel frío | `#EEF3F3` | Remite a una carta de campo sin el beige genérico. |
| Azul mineral | `#1C6A85` | Tiempo, datos y selección de información. |
| Verde azulado | `#277D78` | Condición baja. |
| Ocre | `#B5782B` | Condición moderada. |
| Óxido | `#B9462B` | Atención alta, reservado a datos. |

**Tipo:** Barlow Condensed para títulos y cifras; Source Sans 3 para lectura y controles. El prototipo incluye fuentes web con fallback local. **Composición:** mapa geográfico con relieve WRF y tiempo dominan; prioridades y explicación forman una columna de trabajo. **Movimiento:** reproducción de la línea temporal, navegación del mapa y respuesta a selección; se respeta `prefers-reduced-motion`.

## Autocrítica antes de conectar datos reales

- El mapa geográfico actual ubica la malla histórica con los ejes `wrf_lats` y `wrf_lons` del `static.npz` del reto. Cada salida futura debe validar orientación, coordenadas, hora y cobertura antes de mostrarse.
- La comparación muestra un estado «sin datos» hasta que backend entregue GFS interpolado y modelo para la misma emisión. Un gráfico de diferencia sintético parecería prueba de valor sin serlo.
- El color de nivel debe probarse con usuarios y herramientas de contraste; el texto y la lista mantienen la información aunque el color no se distinga.
- El prototipo trabaja con campos WRF históricos reales y un índice de condiciones ilustrativo calculado para el piloto. No pasa a estado «emisión real» hasta consumir pesos finales, preprocesamiento completo, índice documentado y metadatos de emisión.
