# v10 · Cabeza lineal por píxel + especialista en viento

**Fecha:** 2 dic 2026 · **Notebook:** `notebook_v10.ipynb`, `notebook_v10_full.ipynb`

## Qué tiene
- **Cabeza lineal por píxel** sobre la anomalía del GFS (estilo DeepESD) en `lineal`
- `lineal_seco` (proxy de estación seca en FiLM) y `viento` (pérdida solo U/V)
- Poda de variantes por mitades de junio
- `notebook_v10_full`: FULL reanudable que guarda cada modelo

## Qué no tiene (o qué le faltaba)
- Cabeza lineal en las demás variantes

## Resultado
- **Validación:** Fold M por semilla: lineal 0.4521 / 0.4482 · largo 0.4446 / 0.4382 · regional 0.4367 / 0.4401 · lineal_seco 0.4501 / 0.4297 (inestable). Ensamble honesto 0.4659
- **LB público:** —

## Veredicto
**La cabeza lineal fue la mayor mejora individual.** lineal_seco y regional descartadas.
