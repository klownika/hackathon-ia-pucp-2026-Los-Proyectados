# Data
- `raw/hackathon-ia-pucp-2026.zip`: data original de la competencia (train.npz, test.npz, static.npz, sample_submission.csv). Sin cambios.
- `docs/`: guía del participante y descripción del reto.

| | Forma | Periodo |
|---|---|---|
| GFS (entrada) | (horas, 17, 13, 4) · RH, T, U, V a 27 km | train 18 feb – 30 jun 2024 · test 2 jul – 4 ago 2024 |
| WRF (objetivo) | (horas, 70, 35, 4) a 3 km | solo train |
| Estáticos | DEM 70×35, lat/lon de ambas grillas | |

**Métrica:** 1 − promedio(RMSE_v / DENOM_v), DENOM = [25.36, 2.0652, 2.6776, 2.0876]. Se evalúan las horas 00, 03, …, 21 UTC.
