# Bitácora de experimentos · Hackathon IA PUCP 2026 · Los Proyectados
**Downscaling GFS 27 km (17×13) → WRF 3 km (70×35), Cordillera Blanca · RH, T, U, V**

Todo lo que probamos del 1 al 4 de diciembre de 2026: qué funcionó, qué no y por qué. El modelo final está en `notebook_final.ipynb`.
La versión con celdas que reproducen los hallazgos con la data está en `bitacora_experimentos.ipynb`.

## Resumen
- **Mejor LB público: 0.51063** (v12 + 00 UTC dedicado + suavizado de viento + análogos). Validación honesta en junio: 0.467.
- **Modelo final**: una sola U-Net con FiLM y **cabeza lineal por píxel**, promediada sobre 14 semillas, con la pérdida igual a la métrica.
- **Lo que más rindió**: la cabeza lineal por píxel, más semillas, y tres correcciones baratas al final (00 UTC, suavizado y análogos).
- **Lo que no rindió**: ensambles de variantes, LightGBM, stacking, corrección de sesgo estacional y más de 40 features o post-procesos extra.
- **Por qué nos quedamos en ~0.51**: el error que queda es sobre todo **detalle fino < 18 km** (60–73 % del MSE de T, U y V). Es caos de la corrida del WRF y no se puede deducir del GFS de 27 km.

## 1. Métrica y cómo validamos
- **Score** = 1 − promedio de RMSE_v / DENOM_v, con DENOM = [25.36, 2.0652, 2.6776, 2.0876] (RH, T, U, V). La `sample_submission` (climatología del train) da 0.
- **Fold M**: entrenar con datos hasta el 31 de mayo y validar del 2 al 30 de junio (224 horas evaluadas: 00, 03, …, 21 UTC). Es el corte más parecido al test (julio–agosto).
- **Regla para aceptar un cambio**: debe ganar en **las dos mitades de junio** (2–15 y 16–30) y no empeorar en mayo. Así evitamos elegir perillas por suerte.
- **Relación val → LB**: el LB público sale ≈ validación honesta + 0.04. El público son ~10 días, así que diferencias < 0.005 son ruido.
- El modelo de entrega (**FULL**) se reentrena con todo el train, incluido junio.

## 2. Línea de tiempo de versiones

| Versión | Fecha | Qué cambió | Val honesta | LB público |
|---|---|---|---|---|
| v1–v3 | 1 dic | U-Net 64 canales sobre GFS interpolado + DEM + climatología, pérdida = métrica | ~0.44 | — |
| v4 | 1 dic | + GFS como anomalía horaria, medias móviles 24/72/168 h, peso por recencia | — | 0.48854 |
| v6 | 1 dic | + salidas t−1, t, t+1; ridge MOS por píxel | 0.457 (fold A) | 0.49464 |
| v7 | 1–2 dic | fold M; variantes base / regional; β escalar; método delta | 0.4635 | — |
| v8 | 2 dic | ventana larga del GFS, features con screening, LightGBM, stacking NNLS, encoger por escala | 0.4601 | 0.50188 |
| v10–v11 | 2 dic | **cabeza lineal por píxel** (`lineal`), poda de variantes, FULL reanudable | 0.4659 | — |
| **v12** | 3 dic | **un solo modelo `lineal` × 14 semillas, todo fijo** | **0.4673** | 0.50501 |
| v12 + 00 UTC | 4 dic | modelo dedicado a las 00 UTC | — | 0.50745 |
| + suavizado U/V | 4 dic | suavizado parcial del viento | +0.0037 jun | 0.51006 |
| **+ análogos** | 4 dic | AnEn del detalle fino | +0.0027 jun | **0.51063** |
| v13 | 4 dic | + GFS de las próximas 00 UTC e índices térmicos | 0.4671 (empate) | no se subió |

## 3. Lo que funcionó

| Idea | Evidencia | Ganancia |
|---|---|---|
| **Pérdida = métrica** (RMSE/DENOM por variable) | sin ella RH dominaba el entrenamiento | base de todo |
| **GFS como anomalía horaria** + medias móviles 24/72/168 h + recencia | v4 | LB 0.48854 |
| **Salidas t−1, t, t+1** y mezcla con vecinos t±1 en el viento (peso 0.25) | v6 | LB +0.006 |
| **Más semillas** (ensamble de la misma red) | v7: 2 → 6 modelos | val +0.009, lo que más rindió en v7 |
| **Features que cambian día a día**, elegidas con screening en un ridge: gradiente vertical de T (`gamma`), amplitud diaria de T (`dtr`), RH corregida por altura, insolación sobre la ladera, exposición al viento (Sx), Liston–Elder | `gamma` T +0.019, `dtr` T +0.008 en el ridge | entran a la U-Net |
| **Cabeza lineal por píxel** sobre la anomalía del GFS (estilo DeepESD) | v10, 1 semilla: `lineal` 0.452 vs `regional` 0.437 | **la mayor mejora individual** |
| **Encogimiento β fijo por escala** (T 1.2 en media y escala grande; viento 1.1) | T .452 → .430 | val +0.005 |
| **Un solo modelo, todo fijo** (nada re-elegido en junio) | v12 0.4673 vs v8 0.4601 | LB +0.003 |
| **Modelo dedicado a las 00 UTC** (ridge por píxel sobre el GFS crudo) | a las 00 el WRF ≈ GFS (ver 6.1) | LB +0.0024 (v12), +0.004 (v8) |
| **Suavizado parcial de U y V** (caja 7×7 ≈ 21 km, α 0.20 / 0.24, sin las 00) | junio +0.0046 / +0.0028 por mitad | LB +0.0026 |
| **Análogos (AnEn)**: 15 horas del train con el GFS más parecido, misma hora UTC; se suma su detalle fino del WRF | junio +0.0024 / +0.0030 | LB +0.0006 |

## 4. Lo que no funcionó

### 4.1 Arquitectura y ensambles
| Idea | Resultado | Por qué |
|---|---|---|
| LightGBM por (hora, píxel) | val 0.34 (T 0.69) | los árboles no extrapolan el cambio de estación |
| Stacking NNLS de variantes + ridge | elegía pesos casi iguales; no superó a `lineal` sola | variantes muy correlacionadas |
| Variantes `regional`, `largo`, `largo_suave`, `largo_a30`, `lineal_seco`, `viento` | todas por debajo de `lineal`; `lineal_seco` inestable | más ruido que señal |
| `lineal_fis` (ventana larga + física en la cabeza lineal) | 0.4585 vs 0.4673 | sobreajusta |
| v13 `lineal_nx` (GFS de las próximas 00 UTC + 3 índices térmicos) | 0.4671 vs 0.4671 (Δ 0.0000) | la red ya tenía esa información |
| Cascada T/RH → viento | descartada sin entrenar | la U-Net ya predice las 4 variables juntas |
| Transformers, difusión, GAN | descartados por la literatura | con ~2 900 horas la U-Net + MSE gana en RMSE |
| SGDR, bootstrap masivo, TTA con desplazamientos o volteos | +0.001 como mucho | fuera de distribución o redundante |

### 4.2 Features
| Idea | Resultado |
|---|---|
| Anomalía contra la media de 30 días (`slow30`) | ridge T −0.075 |
| Ventana larga de 16 índices de dominio (`long`) | ridge T −0.021 |
| Tendencias t−1, t−2 explícitas | nulo: ya son combinación lineal de las entradas |
| Viento en polares, ángulo de giro de dirección | negativo fuera de muestra; giros > 90° son solo 7 % |
| Advección de T y RH | +0.005 / +0.001: no gana en las dos mitades |
| Deformación, flujo contra el relieve | negativo fuera de muestra |
| Features de la corrida del GFS (valor a las 00, media desde las 00) | +0.003 en junio, no transfiere |

### 4.3 Corregir sesgo o estación
| Idea | Resultado | Por qué |
|---|---|---|
| Método delta (clim reciente + cambio del GFS) | M eligió α = 0 | no anticipa julio–agosto |
| Modelo del nivel medio del dominio | peor (RH −21 vs −15) | el nivel ya calza; su error es día a día |
| Sesgo fijo píxel × hora | +0.014 dentro de junio, ~0 fuera | correlación ~0 con la tendencia del train |
| β por píxel en el borde oeste | −0.0003 | no transfiere a FULL |
| β por hora | cambia de signo entre junio y mayo | sobreajuste |
| Recortar entradas fuera de rango, régimen × hora | empeoran lejos del train | el test es más seco que junio |

### 4.4 Post-procesos
| Idea | Resultado |
|---|---|
| 15 variantes de suavizado (por hora, anisótropo, bilateral con DEM, multiescala, vectorial) | \|Δ\| ≤ 0.0004 sobre el suavizado simple |
| 6 variantes de análogos (anomalía completa, trayectoria, pesos por hora) | nada sobre el AnEn simple |
| Propagar el error conocido de las 00 a las horas siguientes | correlación ≤ 0.18; +0.0006 |
| Modelo dedicado a las 03 UTC; afinar el de las 00 (λ, 4×4, presión de vapor) | el WRF ya se alejó del GFS; las 00 ya están en su techo |
| Calibración no lineal: isotónica, saturación de RH, cruce RH–T, cuantiles | lo que gana en junio es deriva que FULL ya absorbe |
| Otras escalas: θ, punto de rocío, humedad específica, logit de RH, viento rotado por el valle | θ nulo por construcción; el resto es ruido o peor |

## 5. Hallazgos sobre los datos
1. **El WRF se reinicia cada día a las 00 UTC.** A esa hora el campo es casi el GFS interpolado: rugosidad de U/V 0.04 vs ~1.5 en otras horas (ver 6.1). Por eso las 00 tienen un modelo propio.
2. **El error restante es detalle fino.** En v12 la escala < 18 km es el 44 % del MSE de RH, 60 % de T y 72–73 % de U/V. La media del dominio pesa solo 23 % (RH) y 14 % (T).
3. **Horas difíciles**: 06–12 y 21 UTC; V a las 21 UTC carga el 19 % del error de V.
4. **El test es más seco y anómalo que junio** (RH del GFS 70 % vs 74 % en junio y ~81 % en feb–may; ver 6.2). Lo aprendido en junio transfiere solo en parte.
5. **Los errores de RH y T están anticorrelacionados** (−0.43, hasta −0.64 en la tarde): cuando la red se equivoca caliente, se equivoca seca. No se puede aprovechar sin saber el error de T.
6. **Borde oeste**: ~20 píxeles (columnas 0–1) cargan ~15 % del error de U, sin corrección que transfiera.

## 6. Evidencia con la data

### 6.1 El WRF se reinicia a las 00 UTC
Rugosidad espacial del WRF (|laplaciano| medio) por hora. A las 00 el campo es suave como el GFS; desde la 01 recupera el detalle.
| Hora UTC | RH | T | U | V |
|---|---|---|---|---|
| **00** | **6.66** | **0.09** | **0.04** | **0.03** |
| 01 | 7.97 | 1.73 | 1.26 | 1.09 |
| 03 | 8.46 | 1.76 | 1.49 | 1.38 |
| 06 | 9.11 | 1.79 | 1.55 | 1.44 |
| 09 | 9.43 | 1.82 | 1.59 | 1.47 |
| 12 | 9.47 | 1.60 | 1.70 | 1.54 |
| 15 | 8.28 | 1.73 | 1.63 | 1.46 |
| 18 | 7.97 | 1.87 | 1.70 | 1.61 |
| 21 | 8.10 | 1.79 | 1.72 | 1.69 |

### 6.2 El test es más seco que todo el train
Media mensual del GFS en el dominio (RH en %, T en K).
| Mes | RH (%) | T (K) | U | V |
|---|---|---|---|---|
| 2024-02 | 80.4 | 289.5 | 0.04 | 1.08 |
| 2024-03 | 81.8 | 289.3 | −0.36 | 0.96 |
| 2024-04 | 82.1 | 288.8 | −0.44 | 1.05 |
| 2024-05 | 79.5 | 288.0 | −0.57 | 1.17 |
| 2024-06 | 73.7 | 287.1 | −0.57 | 1.04 |
| **2024-07 (test)** | **70.2** | **286.8** | −0.92 | 1.02 |
| **2024-08 (test)** | **70.2** | **287.2** | −0.46 | 0.97 |

## 7. Lecciones
- **Validar con un corte temporal parecido al test y exigir que la mejora aparezca en las dos mitades** nos salvó de varias ideas que ganaban por suerte (β por hora, sesgo píxel × hora, calibraciones).
- **Simple y fijo le ganó a complejo y elegido**: v12 (un modelo, todo fijo) superó a v8 (ensamble + stacking + perillas elegidas en junio).
- **Mirar la data cruda paga más que agregar features**: el reinicio de las 00 UTC dio más que cualquier feature nueva.
- **El techo lo pone el caos del WRF**: el detalle < 18 km no está en el GFS. Para ir más allá haría falta otra fuente (más niveles del GFS, observaciones) o modelar la incertidumbre, no la media.
