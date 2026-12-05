# v04 · Pérdida = métrica, GFS en anomalía, estación

**Fecha:** 1 dic 2026 · **Notebook:** `notebook_v4.ipynb`

## Qué tiene
- Pérdida = Σ RMSE_v / DENOM_v por batch
- GFS como anomalía horaria + valor absoluto en t
- Medias móviles del GFS de 24 h, 72 h y 7 días
- Pesos por recencia (fin de junio pesa 3× febrero)
- Método delta (clim reciente + cambio del GFS) con peso α por variable
- Orientación de ladera (aspect)

## Qué no tiene (o qué le faltaba)
- Horas futuras del GFS
- Supervisión de horas vecinas

## Resultado
- **Validación:** Fold A 0.4501 honesta · 0.4661 con mezcla y delta
- **LB público:** **0.48854**

## Veredicto
Se mantuvo todo salvo el delta (después M eligió α = 0).
