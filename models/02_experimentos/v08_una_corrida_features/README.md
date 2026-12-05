# v08 · Todo en una corrida: features, LightGBM, stacking

**Fecha:** 2 dic 2026 · **Notebook:** `notebook_v8.ipynb`

## Qué tiene
- El fold M elige todo solo y FULL reentrena; `params_M.json`
- Ventana larga del GFS (t-72 … t+24 cada 3 h)
- Features diarias con screening en ridge: gamma, RH corregida, amplitud diaria de T, insolación, Sx, Liston–Elder
- LightGBM, stacking NNLS, encoger por escala y eje del valle, importancia por permutación, control de 11 h

## Qué no tiene (o qué le faltaba)
- Cabeza lineal
- Modelo dedicado a 00 UTC

## Resultado
- **Validación:** Val 0.4601. Screening: gamma T +0.019, dtr T +0.008; slow30 T −0.075 y long T −0.021 (fuera). LightGBM 0.34 (no extrapola la estación)
- **LB público:** **0.50188** (+00 UTC: **0.50592**)

## Veredicto
Se mantuvieron las features con screening. LightGBM, NNLS y slow30 descartados.
