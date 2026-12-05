# v13 · v12 + GFS de las próximas 00 UTC + índices térmicos

**Fecha:** 4 dic 2026 · **Notebook:** `notebook_v13.ipynb`

## Qué tiene
- Variante `lineal_nx`: GFS de las próximas 00 UTC y 3 índices térmicos del dominio
- Entra solo si gana ≥ 0.002 en junio y en las dos mitades
- Mismas 3 correcciones finales

## Resultado
- **Validación:** Empate exacto: 0.4671 vs 0.4671 (mitades +0.0002 / +0.0001). FULL entrenó solo `lineal`
- **LB público:** no se subió (sería = v12)

## Veredicto
Descartada.
