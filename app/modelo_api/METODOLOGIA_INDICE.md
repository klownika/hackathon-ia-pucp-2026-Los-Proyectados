# Metodología del Índice de Condiciones Favorables a la Propagación (ICP)

> **Alcance y nomenclatura:** Este índice resume condiciones **meteorológicas y topográficas** que favorecen la desecación del combustible vegetal y la propagación de un incendio en la Cordillera Blanca. **No** equivale al Fire Weather Index (FWI) oficial del SENAMHI ni representa una probabilidad calibrada de ignición humana.

---

## 1. Fuentes de datos utilizadas

1. **Salida de superresolución a 3 km (`70 × 35`, cada 3 h, +0 a +72 h)** generada por el modelo `v12` alimentado con GFS de Open-Meteo:
   - `RH` (%): humedad relativa a 2 m.
   - `T` (°C): temperatura a 2 m (`T_K - 273.15`).
   - `U`, `V` (m/s): componentes zonal y meridional del viento a 10 m, y rapidez $\text{ws} = \sqrt{U^2 + V^2}$.
2. **Modelo Digital de Elevación (`dem`, `70 × 35`, en metros)** de `static.npz` (NASA SRTM remuestreado a 3 km):
   - Elevación sobre el nivel del mar $z$ (m).
   - Gradientes de pendiente $(g_x, g_y) = \nabla z / 3000\text{ m}$ (adimensional, m/m).

---

## 2. Fórmula por componentes (acotados en $[0, 1]$)

### A. Subíndice de sequedad y desecación atmosférica (`C_dry`, peso `0.55`)
En valles y laderas andinas, la capacidad del aire para secar pastizales y pajonales depende del **Déficit de Presión de Vapor (VPD)** y de humedades relativas bajas sostenidas:

1. Presión de vapor de saturación (Tetens):
   $$e_s(T) = 0.6108 \exp\left(\frac{17.27\,T}{T + 237.3}\right) \quad [\text{kPa}]$$
2. Déficit de presión de vapor:
   $$\text{VPD} = e_s(T) \cdot \left(1 - \frac{\text{clip}(\text{RH}, 0, 100)}{100}\right) \quad [\text{kPa}]$$
3. Normalización en rango andino (`0.15` a `2.20 kPa`) combinada con sequedad directa de `RH` (`75 %` → `20 %`):
   $$s_{\text{vpd}} = \text{clip}\left(\frac{\text{VPD} - 0.15}{2.20 - 0.15}, 0, 1\right), \qquad s_{\text{rh}} = \text{clip}\left(\frac{75 - \text{RH}}{55}, 0, 1\right)$$
   $$C_{\text{dry}} = 0.65\, s_{\text{vpd}} + 0.35\, s_{\text{rh}}$$

### B. Subíndice de empuje por viento (`C_wind`, peso `0.30`)
La velocidad del viento a 10 m acelera la propagación y la inclinación de llama:
$$C_{\text{wind}} = \text{clip}\left(\frac{\text{ws}}{12.0}, 0, 1\right)$$
*(12 m/s ≈ 43 km/h corresponde al extremo superior típico observado en la malla a 3 km).*

### C. Factor de alineación viento–pendiente (`C_slope`, peso `0.15`)
El fuego avanza mucho más rápido cuando el viento sopla **ladera arriba** (alineado con el gradiente ascendente $\nabla z = (g_x, g_y)$):
- Magnitud de pendiente: $m = \sqrt{g_x^2 + g_y^2}$, peso topográfico $s_{\text{mag}} = \text{clip}(m / 0.25, 0, 1)$.
- Coseno direccional viento vs. ascenso: $\cos\theta = \frac{U g_x + V g_y}{\text{ws} \cdot m + \varepsilon}$.
- Empuje efectivo ladera arriba:
  $$C_{\text{slope}} = \text{clip}(\cos\theta, 0, 1) \cdot s_{\text{mag}} \cdot \text{clip}\left(\frac{\text{ws}}{8.0}, 0, 1\right)$$

### D. Máscara altitudinal de combustible (`F_alt`)
En la Cordillera Blanca, por encima de ~`4,600–4,800 m` predominan roca desnuda y glaciares sin cobertura vegetal continua. Para evitar falsas alertas sobre nevados:
$$F_{\text{alt}}(z) = \text{clip}\left(\frac{5000 - z}{5000 - 4500}, 0, 1\right)$$
*(1.0 por debajo de 4,500 m; atenuación lineal hasta 0.0 a partir de 5,000 m).*

### E. Índice final (`0–100`)
$$\text{ICP} = \text{round}\Big(100 \cdot F_{\text{alt}}(z) \cdot \big(0.55\,C_{\text{dry}} + 0.30\,C_{\text{wind}} + 0.15\,C_{\text{slope}}\big)\Big)$$

---

## 3. Niveles operativos (alineados con la UI de Pulso de Ladera)

| Rango ICP | Nivel | Interpretación operativa para prevención |
|---|---|---|
| `0 – 44` | **Baja** | Condiciones atmosféricas poco favorables a propagación rápida. |
| `45 – 69` | **Moderada** | Vigilancia preventiva; evitar quemas agrícolas ante rachas de tarde. |
| `70 – 100` | **Alta** | Condiciones críticas (aire seco + viento/pendiente): priorizar patrullaje en sectores señalados. |

---

## 4. Limitaciones documentadas
1. **Sin mapa de combustible real aún:** la máscara altitudinal (`4,500–5,000 m`) es una aproximación topográfica; en una siguiente versión debe cruzarse con mapas de cobertura vegetal (SERFOR/MINAM).
2. **Sin precipitación ni humedad del suelo en el modelo base:** el modelo WRF de la competencia predice `RH`, `T`, `U` y `V`, no lluvia; en el producto puede incorporarse lluvia acumulada de Open-Meteo como capa externa separada.
3. **Incertidumbre de escala fina:** en validación de junio (`Fold M`), el RMSE físico del modelo es `~0.89 °C` en `T`, `~9.4 %` en `RH` y `~1.5–1.6 m/s` en viento, con errores de `T` y `RH` anticorrelacionados (`-0.43`). Por ello, el índice debe leerse por **sectores/zonas y ventanas de 3 h**, no como certeza puntual en una parcela individual.
