# v01 · U-Net residual + ridge por píxel

**Fecha:** 1 dic 2026 · **Notebook:** `notebook_v1.ipynb`

## Qué tiene
- U-Net de 64 canales a 3 km que predice la corrección sobre la climatología horaria del WRF
- Relieve (pendiente, curvatura, TPI), hora del día, mapa aprendido por píxel y contexto de toda la grilla GFS (FiLM)
- GFS de t-5 a t; pérdida pesada como la métrica; EMA y varias semillas
- Ridge por píxel como línea base y mezcla U-Net + ridge con pesos por variable
- Validación temporal: fold A (16–30 jun) y fold B (1–15 jun)

## Qué no tiene (o qué le faltaba)
- GFS como anomalía, horas futuras del GFS, medias móviles
- Regularización: sobreajusta después de la época ~35

## Resultado
- **Validación:** Fold A 0.4499 (inflado por elegir época y mezcla en el mismo fold); honesta ≈ 0.440–0.445
- **LB público:** —

## Veredicto
Base del proyecto. Se mantuvo la U-Net + FiLM + mapa por píxel.
