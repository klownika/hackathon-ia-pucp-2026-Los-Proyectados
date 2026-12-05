# v03 · Mejor época por variable + contexto de viento

**Fecha:** 1 dic 2026 · **Notebook:** `notebook_v3.ipynb`

## Qué tiene
- 64 canales con regularización moderada, 50 épocas
- Mejor época elegida por separado para RH, T, U y V
- GFS de t-12 y t-24; velocidad, divergencia y vorticidad del viento GFS

## Qué no tiene (o qué le faltaba)
- Pérdida igual a la métrica (RH pesaba demasiado y V muy poco)
- Adaptación al cambio de estación

## Resultado
- **Validación:** Mejor que v1 y v2 en el fold A
- **LB público:** —

## Veredicto
Se mantuvo: contexto de viento y épocas por variable.
