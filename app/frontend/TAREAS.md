# Tareas del piloto · cuatro responsables

> **Nota (8-dic-2026):** este documento describe el piloto HTML y el plan original. La implementación vigente es la app React conectada a `/api/v1`; ver [app/frontend/README.md](README.md). El piloto queda en [piloto/](piloto/README.md).

**Objetivo de la primera entrega:** una persona de prevención puede abrir la demo y entender lugar, hora, condiciones y procedencia sin explicación oral. La pantalla actual ya tiene mapa, capas, línea temporal, localidades, ficha y CSV; el trabajo empieza sobre ese piloto. Mientras muestre `piloto/assets/demo_wrf.js`, todo sigue rotulado como **datos históricos de ejemplo**.

## Reparto del equipo

| Responsable | Enfoque | Primera entrega revisable |
| --- | --- | --- |
| Diseñadora | Flujo, composición, textos y estados de interfaz. No se le asigna implementar el frontend. | Pantallas anotadas a 1440, 768 y 390 px, con la función de cada control. |
| Responsable frontend | Implementar el diseño y la interacción en la página; conectar después los datos del backend web. | Interfaz navegable que cumple UI-3 a UI-5 y consume un cuadro de prueba del contrato. |
| Responsable de modelado | Terminar y reproducir el modelo utilizable para inferencia, con los mismos pesos y preprocesamiento del trabajo de competencia. | Función de inferencia y artefactos verificables, separados de la página web. |
| Responsable backend web | Preparar ingesta, contrato, generación de cuadros, caché y estados de la aplicación. | Manifiesto `schema_version: 2` y cuadros que el frontend puede consumir, primero en modo demo. |

La página aún no tiene un modelo conectado ni pesos exportados para inferencia. Existe un notebook documentado del trabajo de modelado, pero no equivale a una emisión real en la web. Los cuatro responsables pueden empezar en paralelo si acuerdan de inmediato el formato de los cuadros y sus unidades.

## Acuerdo inicial entre los cuatro

Antes de implementar la conexión, cerrar un ejemplo de `schema_version: 2` con `status`, `issued_at_utc`, `valid_at_utc`, `lead_hours`, geometría 70 × 35, RH, T, U, V, unidades, localidades y errores. Acordar explícitamente T en kelvin o °C, U/V frente a velocidad de viento, orientación de filas y UTC frente a hora de Perú. El backend web entrega un cuadro **demo** que siga este contrato; el frontend lo usa para desarrollar mientras modelado prepara la inferencia. Diseño recibe los estados que debe representar: demo, cargando, emisión válida, caducado y sin datos.

## Fase A · interfaz primero

| ID | Responsable | Tarea | Entrega y criterio de cierre |
| --- | --- | --- | --- |
| **UI-1** | Diseñadora | Cerrar el recorrido principal: elegir hora → identificar localidad → leer motivo y variables → consultar fuente. Revisar el lenguaje del titular, lista y ficha. | Un flujo de una pantalla y textos finales. Se distingue claramente el valor de la hora elegida del pico de la muestra. No se habla de alerta oficial, probabilidad de incendio ni hora segura para quemar. |
| **UI-2** | Diseñadora | Redibujar la pantalla existente con mapa como pieza principal, tiempo visible, lista legible y ficha contextual. Resolver la duplicación de estados y la jerarquía de botones pendientes. | Diseño anotado a 1440, 768 y 390 px; especifica color, tipografía, espaciado, foco, leyenda y estados demo/cargando/sin datos. Cada bloque indica qué decisión ayuda a tomar. |
| **UI-3** | Frontend | Aplicar UI-2 en `piloto/index.html` sin sustituir la muestra histórica ni rehacer el producto. | Mapa, hora, capa, lista, ficha y gráfico siguen sincronizados. En móvil se puede completar el recorrido sin desplazamiento horizontal ni controles tapados. |
| **UI-4** | Frontend; revisión de diseño | Mejorar la lectura de mapa y gráfica: orientación norte, límite de cobertura, leyenda con unidades; ejes X = hora de Perú e Y = índice propio 0–100. Explicar qué representa una celda de ~3 km. | Una persona identifica qué significan color, hora, relieve, celda, variable y nivel sin ayuda. Al cambiar de capa, leyenda y unidades cambian con ella. |
| **UI-5** | Frontend | Revisar selección por ratón, tacto y teclado, contraste, foco visible, estados sin Internet y exportación rotulada como demo. | Probar 1440, 768 y 390 px; selección mapa/lista; cambio de hora/capa; gráfico; copia/CSV; mapa sin teselas. Registrar defectos concretos y corregir los que impiden la tarea principal. |
| **UI-6** | Diseñadora; apoyo de frontend | Prueba breve con una persona de prevención o, si no está disponible, con alguien ajeno al equipo. | La persona responde: «¿qué localidad revisarías, cuándo y por qué?». Registrar su respuesta y dos dudas observadas; ajustar la interfaz según esa evidencia. |

**Primer corte para revisión:** UI-1 y UI-2 antes de seguir puliendo CSS. Después UI-3 y UI-4; cerrar con UI-5 y UI-6. El botón de reproducción existente se conserva en esta fase: solo se toca si falla una prueba del recorrido principal.

## Fase B · datos reales en paralelo

| ID | Responsable | Tarea | Entrega y criterio de cierre |
| --- | --- | --- | --- |
| **MOD-1** | Modelado | Cerrar el modelo y exportar pesos; reproducir preprocesamiento e inferencia del notebook de competencia. | Una muestra conocida produce salida 70 × 35 × 4; se documentan forma, unidades, orientación, finitud y versión. |
| **MOD-2** | Modelado | Entregar al backend web una función o proceso de inferencia con entrada y salida definidas. | El backend puede ejecutarlo sin copiar lógica del notebook ni inventar predicciones. |
| **WEB-1** | Backend web | Publicar primero un manifiesto y cuadros **demo** según el contrato acordado; incluir errores y estados de datos. | El frontend puede cargar, validar y mostrar los cuadros aunque MOD-1 aún no termine. |
| **WEB-2** | Backend web | Alinear la ingesta GFS con ventanas y variables reales de MOD-1; preparar caché, hora de emisión y fallas. | Para cada emisión se conoce `issued_at_utc`, horas disponibles, fuente y motivo de falla. No se asume que la ventana corta del ejemplo basta. |
| **WEB-3** | Backend web; apoyo de modelado | Ejecutar MOD-2 y generar `schema_version: 2` con geometría, índice propio, localidades y cuadros de +0 a +72 h cada 3 h. | 25 cuadros reales completos; cada cuadro tiene hora válida, unidades, grilla, valores de zonas y procedencia. Mapa, lista y ficha consumen la **misma** hora. |
| **INT-1** | Frontend + backend web | Cambiar de `piloto/assets/demo_wrf.js` al manifiesto validado, sin perder la demo como modo separado. | `live` solo aparece si la emisión pasa validación; faltantes, caducidad y fuera del dominio muestran un estado explícito. |
| **INT-2** | Todo el equipo | Revisar una emisión de extremo a extremo y preparar evidencia para la entrega. | Se puede seguir GFS → pesos → variables → índice → celda/localidad → CSV; horas, orientación y valores coinciden. |

## Fuera del primer corte

Comparador GFS/modelo, replay de incendios, capas externas y asistente LLM quedan después de UI-1…UI-6, MOD-1…MOD-2 y WEB-1…WEB-3. Sus botones pueden mostrar estado pendiente, como ahora. Activarlos requiere datos verificables; una captura o una serie de ejemplo no demostraría el valor del modelo.

Referencias de implementación: [README del frontend](README.md), [README del piloto HTML](piloto/README.md), [contrato del piloto](PILOTO_FRONTEND.md), [propuesta de interacción](PROPUESTA_APP_WEB.md) y [brief visual](DESIGN_BRIEF.md).
