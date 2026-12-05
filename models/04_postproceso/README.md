# Post-procesos (celdas que van al final del notebook, CPU)
Se aplican en este orden sobre `submission_FULL.csv`:

| Celda | Qué hace | Junio | LB público |
|---|---|---|---|
| `celda_00utc.py` | A las 00 UTC el WRF se reinicia y ≈ GFS interpolado. Un ridge por píxel sobre el GFS crudo reemplaza solo esas horas | .21 .11 .07 .08 vs .26 .25 .26 .25 de la U-Net | +0.0024 (v12) · +0.004 (v8) |
| `celda_suavizado_viento.py` | Suavizado parcial de U y V: caja 7×7 (~21 km), α 0.20 / 0.24, sin tocar las 00 | +0.0046 / +0.0028 | +0.0026 |
| `celda_anen.py` | Análogos (AnEn): 15 horas del train con el GFS más parecido (misma hora UTC), se suma su detalle fino del WRF. Pesos RH .40, T 0, U .22, V .30 | +0.0024 / +0.0030 | +0.0006 |

`celda_full_reanudable.py`: FULL que guarda cada modelo y retoma si Kaggle corta la sesión.
`postproc_*.py`: versiones en función de los mismos post-procesos (para usarlos fuera del notebook).

**Probados y descartados:** 15 variantes de suavizado, 6 de análogos, modelo dedicado a las 03 UTC, propagar el error de las 00,
calibración no lineal (isotónica, saturación de RH, cruce RH–T, cuantiles), otras escalas (θ, punto de rocío, viento rotado).
