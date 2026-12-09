# Reporte del producto · Los Proyectados — Pulso de Ladera

**Integrantes:** Jhon, Gaby, Stephen, Piero
**Producto:** se ejecuta en local con Docker; ver [README](README.md#cómo-ejecutar)
**Video pitch:** **[completar: link]**

---

## 1. ¿Qué modelo o arquitectura usaron?

Usamos una **U-Net con capas FiLM** que convierte el GFS de ~27 km (17 × 13) en mapas de 3 km (70 × 35) de humedad relativa, temperatura y viento (U, V). La red recibe el contexto regional del GFS, un mapa por píxel y termina en una **cabeza lineal por píxel**. Entrenamos con una pérdida igual a la métrica oficial y promediamos **14 semillas** (última época EMA). Las horas vecinas se mezclan con pesos t±1 [0, 0, 0.25, 0.25] y la salida se reescala con un β por variable (T 1.2 / 1.2 / 0.95, viento 1.1, RH 1). Después aplicamos tres correcciones: un modelo dedicado a las 00 UTC, suavizado del viento (U y V) y un ajuste por análogos.

Validamos con un **corte temporal** (fold M, 3 semillas), nunca con una partición aleatoria de horas. Con los parámetros fijados reentrenamos con todo el train. El detalle está en [models/05_modelo_final/README.md](models/05_modelo_final/README.md) y en la [bitácora de experimentos](models/BITACORA_EXPERIMENTOS.md).

| | |
|---|---|
| Arquitectura | U-Net + FiLM, cabeza lineal por píxel, ensamble de 14 semillas, posproceso 00 UTC + suavizado de viento + análogos |
| Parámetros / tamaño de los pesos | **[completar]** |
| Score en el leaderboard público | **0.51063** |
| Score en tu validación local | **0.467** (RH 0.371 · T 0.431 · U 0.603 · V 0.726) |
| Tiempo de inferencia (24 horas de pronóstico) y hardware | **[completar]** · entrenamiento completo ≈ 2 h en Kaggle con GPU T4/P100 |

## 2. ¿Para quién es y qué problema le resuelve?

Es para la **oficina de Gestión del Riesgo de Desastres de las municipalidades del Callejón de Huaylas** (Huaraz, Carhuaz, Yungay, Caraz, Recuay) y para los guardaparques y brigadas que salen a prevenir incendios forestales en la temporada seca. Muchos de esos incendios empiezan como quemas de pastos o rastrojos que se escapan cuando el aire está seco y el viento sube por la ladera.

Hoy esa oficina decide dónde patrullar y cuándo avisar a las comunidades con pronósticos regionales. Una celda de ~27 km mezcla el fondo del valle (≈ 2 500 m) con laderas y nevados de más de 5 000 m, así que no dice en qué sector ni a qué hora el aire se vuelve peligroso. Con Pulso de Ladera la oficina ve **qué sector revisar primero y en qué ventana de horas**, y avisa a los presidentes comunales **antes** de esa ventana, no cuando ya hay humo.

## 3. ¿Cuál es la propuesta de valor del producto?

En una sola pantalla, la oficina sabe **dónde y cuándo** concentrar el patrullaje y los avisos de las próximas 72 horas, y envía el aviso a las comunidades en un clic.

Donde el GFS da un solo valor, el producto da 81 (una celda de 27 km equivale a 9 × 9 celdas de 3 km). Cubre 2 450 celdas del Callejón en 25 horizontes, de +0 a +72 h cada 3 h. Esto permite enfocar recursos escasos (pocas brigadas, una cisterna) en los sectores y horas críticos en vez de repartirlos por todo el distrito.

## 4. ¿Por qué tu producto es diferente a algo usual?

- **Responde a una decisión, no solo muestra el clima.** Una app de clima dice «23 °C, 40 % de humedad». Pulso de Ladera ordena los sectores por un índice de condiciones favorables a la propagación y muestra la ventana crítica de cada uno («Carhuaz, Mar 13:00–16:00»).
- **Está pensado para la montaña.** El índice combina el déficit de presión de vapor, el viento y el **viento que sube por la pendiente**. Además atenúa el índice desde los 4 500 m y lo apaga desde los 5 000 m, donde hay roca y glaciar, para no dar falsas alarmas sobre los nevados ([metodología](app/modelo_api/METODOLOGIA_INDICE.md)).
- **Cierra el ciclo con la comunidad.** Desde la ficha del sector se arma el aviso listo para WhatsApp, SMS o un guion para la radio local, con un registro de lo enviado y una lista de acciones preventivas.
- **Es honesto con el dato.** Muestra la fuente, la hora de emisión y si los datos son ilustrativos. El índice no se presenta como el FWI oficial de SENAMHI ni como una probabilidad de incendio.

## 5. ¿Cómo usa el producto la salida de tu modelo?

1. **GFS:** `app/gfs_forecast.py` descarga el pronóstico GFS de Open-Meteo (17 × 13, RH, T, U, V) y lo guarda en caché para no repetir la descarga en cada consulta.
2. **Modelo:** el servicio `app/modelo_api` (FastAPI, puerto 8002) carga los mismos pesos del modelo de competencia. Por cada emisión produce 25 mapas de 70 × 35 con RH, T, U y V, de +0 a +72 h.
3. **Índice:** con esos mapas y el relieve (DEM de `static.npz`), el servicio calcula en cada celda de 3 km el índice de 0 a 100 y lo clasifica en niveles bajo / moderado / alto.
4. **Plataforma:** el backend (FastAPI + SQLite, puerto 3000) valida y guarda cada emisión y la publica en `/api/v1`.
5. **App web (React):**
   - Mapa satelital o topográfico del Callejón con el campo de 3 km por capa (riesgo, humedad, temperatura, viento).
   - Línea de tiempo de 72 h y ranking «Revisar primero».
   - Ficha por sector con su ventana crítica y su gráfico de 72 h.
   - Aviso a las comunidades.

No usamos LLM: los mensajes salen de plantillas con los valores del modelo, para que el texto sea predecible y verificable.

## 6. Limitaciones y próximos pasos

- **El índice no está calibrado con incendios reales.** Es una combinación física razonada, no un modelo entrenado con eventos. *Siguiente paso:* contrastarlo con focos de calor de NASA FIRMS y registros de SERFOR (la capa FIRMS ya está prevista en la interfaz como «pendiente»).
- **El viento es la variable menos confiable** (U 0.603 y V 0.726 frente a RH 0.371 en validación). Por eso pesa menos que la sequedad en el índice, y hay que tomar con cautela la componente de ladera.
- **Fuera de la estación de entrenamiento.** La data va del 18 de febrero al 30 de junio de 2024, pero la temporada de incendios llega hasta octubre. *Siguiente paso:* reentrenar con más meses secos cuando haya data.
- **Error que crece con el horizonte.** El error del GFS aumenta hacia +72 h y el modelo lo hereda. *Siguiente paso:* mostrar la incertidumbre por plazo y comparar GFS interpolado frente al modelo en la misma pantalla.
- **Estado actual del producto.** En modo demo, la app usa un GFS sintético y lo marca como «DATOS ILUSTRATIVOS». El modo live necesita los pesos finales exportados. Las altitudes de los sectores y el protocolo de acciones aún están pendientes de validar con la oficina de gestión del riesgo.
- **Con más tiempo:**
  - Prueba con usuarios reales de la municipalidad.
  - Envío programado de avisos.
  - Mensajes en quechua.
  - Modo sin conexión para el campo.
  - Histórico para revisar cómo se comportó el índice en incendios pasados.
