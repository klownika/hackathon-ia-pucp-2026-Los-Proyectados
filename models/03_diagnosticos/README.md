# Diagnósticos (CPU, no gastan envíos)
| Notebook | Pregunta | Respuesta |
|---|---|---|
| `diagnostico_v10.ipynb` | ¿Dónde está el error? (hora, elevación, magnitud vs dirección del viento, desplazamiento, calibración U/V) | Error en 06–12 y 21 UTC; calibración U/V no transfiere |
| `diagnostico_nivel.ipynb` | ¿El modelo se queda corto en el nivel medio de la estación? | **No.** El nivel calza (RH −15.98 vs −15.41); su error es día a día, no sesgo |
| `diagnostico_borde.ipynb` | ¿Por qué el borde tiene U tan malo? | ~20 píxeles del borde oeste cargan ~15 % del error de U |
| `correccion_borde.ipynb` | ¿Sirve creerle menos a la red en el borde? | **No**, −0.0003 en validación cruzada |
| `diagnostico_residuos.ipynb` | ¿Qué señal no captura? (tendencias t-2, viento polar, giro, advección, deformación) | Ninguna explica el residuo fuera de muestra |
| `bitacora_experimentos.ipynb` | Bitácora con celdas que reproducen los hallazgos | Reinicio del WRF a las 00 UTC y test más seco que el train |
