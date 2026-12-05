# Experimentos (una carpeta por versión)
Cada carpeta tiene el notebook tal como se corrió en Kaggle y un README con qué tiene, qué no tiene, el resultado y el veredicto.
Validación: fold A/B (quincenas de junio) hasta v6; fold M (train ≤ 31 may, val 2–30 jun) desde v7. LB público ≈ validación honesta + 0.04.

| Versión | Fecha | Idea | Validación | LB público |
|---|---|---|---|---|
| [v01](v01_unet_ridge/) | 1 dic | U-Net residual + ridge por píxel | Fold A 0.4499 (inflado por elegir época y mezcla en el mis… | — |
| [v02](v02_regularizada/) | 1 dic | Red más angosta y más regularización | Se quedó corta, sobre todo en T | — |
| [v03](v03_epoca_por_variable/) | 1 dic | Mejor época por variable + contexto de viento | Mejor que v1 y v2 en el fold A | — |
| [v04](v04_perdida_metrica_anomalias/) | 1 dic | Pérdida = métrica, GFS en anomalía, estación | Fold A 0 | **0.48854** |
| [v05](v05_gfs_futuro/) | 1 dic | Horas futuras del GFS (t+1, t+2, t+3) | No se subió por separado; se integró en v6 | — |
| [v06](v06_salidas_t1_ridge_mos/) | 1 dic | Salidas t-1, t, t+1 + ridge MOS por bloque de 3 h | Fold A 0 | **0.49464** |
| [v07](v07_fold_M_variantes/) | 1–2 dic | Fold M + ensamble de variantes | Ensamble de 6 modelos: honesta 0.4635, final 0.4708. Más m… | — |
| [v08](v08_una_corrida_features/) | 2 dic | Todo en una corrida: features, LightGBM, stacking | Val 0.4601. Screening: gamma T +0.019, dtr T +0.008; slow3… | **0.50188** (+00 UTC: **0.50592**) |
| [v09](v09_mas_semillas_mezcla_t1/) | 2 dic | Más semillas + mezcla t±1 por escala | Sin resultado registrado; la idea siguió en v10 | — |
| [v10](v10_cabeza_lineal/) | 2 dic | Cabeza lineal por píxel + especialista en viento | Fold M por semilla: lineal 0.4521 / 0.4482 · largo 0.4446 … | — |
| [v11](v11_lineal_en_todas/) | 2 dic | Cabeza lineal en todas las variantes | Sin resultado registrado; el panel del 3 dic decidió simpl… | — |
| [v12](v12_modelo_unico/) | 3–4 dic | Un solo modelo `lineal` × 14 semillas, todo fijo | Fold M 0.4673 (RH .369 T .431 U .604 V .727). lineal_fis p… | **0.50501** · +00 UTC **0.50745** · +suavizado **0.51006** · +análogos **0.51063** |
| [v13](v13_proximo_00utc/) | 4 dic | v12 + GFS de las próximas 00 UTC + índices térmicos | Empate exacto: 0.4671 vs 0.4671 (mitades +0.0002 / +0.0001… | no se subió (sería = v12) |
