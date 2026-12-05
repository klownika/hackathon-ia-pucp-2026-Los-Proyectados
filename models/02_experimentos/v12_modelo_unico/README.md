# v12 · Un solo modelo `lineal` × 14 semillas, todo fijo

**Fecha:** 3–4 dic 2026 · **Notebook:** `notebook_v12.ipynb`, `notebook_v12_00utc.ipynb`

## Qué tiene
- Solo la variante `lineal`, 14 semillas en FULL
- Todo fijo: última época EMA, mezcla t±1 [0, 0, .25, .25], β T 1.2/1.2/0.95, viento 1.1
- Única decisión en M: `lineal` vs `lineal_fis` (ventana larga + física en la cabeza lineal)
- `notebook_v12_00utc`: + celda del modelo dedicado a las 00 UTC

## Qué no tiene (o qué le faltaba)
- Ridge, LightGBM, NNLS, delta, especialista de viento

## Resultado
- **Validación:** Fold M 0.4673 (RH .369 T .431 U .604 V .727). lineal_fis perdió (0.4585)
- **LB público:** **0.50501** · +00 UTC **0.50745** · +suavizado **0.51006** · +análogos **0.51063**

## Veredicto
**Es el modelo final.**
