# Modelo final · LB público 0.51063
**`notebook_final.ipynb`**: Save & Run All en Kaggle con GPU (T4 o P100) y la data de la competencia como input. ~2 h.
Revisa que la primera línea del log diga `device cuda`.

1. U-Net con FiLM, contexto regional del GFS, mapa por píxel y **cabeza lineal por píxel**, 14 semillas, pérdida = métrica.
2. Todo fijo: última época EMA, mezcla t±1 [0, 0, .25, .25], β por escala (T 1.2 / 1.2 / 0.95, viento 1.1, RH 1).
3. Validación fold M (3 semillas): **0.467** (RH .371, T .431, U .603, V .726). Luego FULL con todo el train.
4. Correcciones: 00 UTC dedicado → suavizado de U y V → análogos.

**Salida que se sube:** `submission.csv` (= `submission_FULL_00utc_suave_anen.csv`).
`notebook_v12_final.ipynb` es la versión con la que se generó el 0.51063 (incluye la comparación con `lineal_fis`, que no se usó); da el mismo resultado.
