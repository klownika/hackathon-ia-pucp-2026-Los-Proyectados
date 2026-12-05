# v06 · Salidas t-1, t, t+1 + ridge MOS por bloque de 3 h

**Fecha:** 1 dic 2026 · **Notebook:** `notebook_v6.ipynb`

## Qué tiene
- La red predice el WRF de t-1, t y t+1 (regulariza) y mezcla las 3 estimaciones
- Época de cada variable elegida sobre la curva del ensamble de semillas; 3 instantáneas promediadas
- Ridge tipo MOS por píxel, variable y bloque de 3 h

## Qué no tiene (o qué le faltaba)
- Un corte de validación parecido al test (A y B son solo media quincena)

## Resultado
- **Validación:** Fold A 0.4569 honesta · 0.4705 final
- **LB público:** **0.49464**

## Veredicto
Se mantuvo la salida t±1 (en el final, mezcla 0.25 solo en U y V).
