# Hackathon IA PUCP 2026 · Downscaling GFS → WRF · Los Proyectados
Pasamos el pronóstico GFS de 27 km (17×13) a la resolución del WRF de 3 km (70×35) en la Cordillera Blanca para humedad relativa,
temperatura y viento (U, V). Se evalúa con un skill score contra la climatología del train.

## Resultado
**Mejor LB público: 0.51063** · validación honesta (junio): 0.467 · modelo en [`05_modelo_final/`](05_modelo_final/)

| Paso | LB público |
|---|---|
| v4 | 0.48854 |
| v6 | 0.49464 |
| v8 | 0.50188 |
| v12 (un solo modelo, cabeza lineal, 14 semillas) | 0.50501 |
| + modelo dedicado a las 00 UTC | 0.50745 |
| + suavizado parcial del viento | 0.51006 |
| **+ análogos del detalle fino** | **0.51063** |

## Estructura
| Carpeta | Contenido |
|---|---|
| [`01_data/`](01_data/) | Data original y bases del reto |
| [`02_experimentos/`](02_experimentos/) | v1 a v13: notebook + README (qué tiene, qué no, resultado, veredicto) |
| [`03_diagnosticos/`](03_diagnosticos/) | Análisis de errores y residuos (CPU) |
| [`04_postproceso/`](04_postproceso/) | Celdas 00 UTC, suavizado y análogos |
| [`05_modelo_final/`](05_modelo_final/) | Notebook final reproducible |
| [`06_submissions/`](06_submissions/) | CSV enviados y las 2 finales |
| [`07_investigacion/`](07_investigacion/) | Papers, mapa de features, paneles |
| [`08_resultados/`](08_resultados/) | Predicciones de validación |
| [`BITACORA_EXPERIMENTOS.md`](BITACORA_EXPERIMENTOS.md) | Todo lo probado: qué funcionó y qué no |
| [`resultados_leaderboard.csv`](resultados_leaderboard.csv) | Tabla de versiones |

## Lo que funcionó
Pérdida = métrica · GFS como anomalía + medias móviles · salidas t±1 · más semillas · features diarias con screening ·
**cabeza lineal por píxel** · encogimiento β fijo · un solo modelo con todo fijo · modelo 00 UTC · suavizado del viento · análogos.

## Lo que no
LightGBM · stacking NNLS · ensamble de variantes · método delta · corrección de nivel o de sesgo píxel × hora · advección, giro del viento,
deformación · calibración no lineal · otras escalas (θ, punto de rocío) · GFS de las próximas 00 UTC (v13, empate).

## Por qué el techo está en ~0.51
El error restante es sobre todo detalle fino < 18 km (60–73 % del MSE de T, U y V): caos de la corrida del WRF que no está en el GFS de 27 km.
