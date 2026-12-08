"""Cálculo del Índice de Condiciones Favorables a la Propagación de Incendios (ICP, 0–100)."""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np

# Zonas de referencia en la Cordillera Blanca (alineadas con demo_wrf.js y app/backend/zonas.py)
DEFAULT_ZONES = [
    {"id": "caraz", "nombre": "Caraz", "lat": -9.048, "lon": -77.810},
    {"id": "yungay", "nombre": "Yungay", "lat": -9.139, "lon": -77.744},
    {"id": "llanganuco", "nombre": "Llanganuco (sector quebrada)", "lat": -9.076, "lon": -77.648},
    {"id": "carhuaz", "nombre": "Carhuaz", "lat": -9.282, "lon": -77.646},
    {"id": "huaraz", "nombre": "Huaraz", "lat": -9.527, "lon": -77.528},
    {"id": "recuay", "nombre": "Recuay", "lat": -9.722, "lon": -77.456},
]

LEVEL_THRESHOLDS = [
    {"level": "Baja", "min": 0, "max": 44},
    {"level": "Moderada", "min": 45, "max": 69},
    {"level": "Alta", "min": 70, "max": 100},
]


def classify_level(score: float | int) -> str:
    """Clasifica el ICP (0–100) en los tres niveles operativos del piloto."""
    if score >= 70:
        return "Alta"
    if score >= 45:
        return "Moderada"
    return "Baja"


def to_lima_str(time_utc: str) -> str:
    """Convierte 'YYYYMMDDHH' UTC a hora local de Perú (UTC-5)."""
    return (datetime.strptime(str(time_utc), "%Y%m%d%H") - timedelta(hours=5)).strftime("%Y-%m-%d %H:00")


def to_iso_utc(time_utc: str) -> str:
    """Convierte 'YYYYMMDDHH' a ISO-8601 UTC."""
    return datetime.strptime(str(time_utc), "%Y%m%d%H").strftime("%Y-%m-%dT%H:00:00Z")


def compute_fire_conditions(fields: np.ndarray, dem: np.ndarray, spacing_m: float = 3000.0) -> dict[str, np.ndarray]:
    """
    Calcula el ICP (0–100) por celda y hora a partir de la salida 3 km del modelo.

    Entrada:
      fields    : (N, 70, 35, 4) float32 -> [RH %, T K, U m/s, V m/s], fila 0 = sur
      dem       : (70, 35) float32 -> elevación en metros, fila 0 = sur
    Salida:
      dict con:
        index           : (N, 70, 35) int16 (0..100)
        vpd_kpa         : (N, 70, 35) float32
        wind_speed      : (N, 70, 35) float32
        dryness         : (N, 70, 35) float32 (0..1)
        wind_comp       : (N, 70, 35) float32 (0..1)
        slope_alignment : (N, 70, 35) float32 (0..1)
        altitude_factor : (70, 35) float32 (0..1)
    """
    rh = np.clip(fields[..., 0].astype(np.float32), 0.0, 100.0)
    temp_c = fields[..., 1].astype(np.float32) - 273.15
    u = fields[..., 2].astype(np.float32)
    v = fields[..., 3].astype(np.float32)
    ws = np.hypot(u, v).astype(np.float32)

    # 1. Sequedad atmosférica (VPD + déficit de RH)
    es_kpa = 0.6108 * np.exp((17.27 * temp_c) / np.maximum(temp_c + 237.3, 1.0))
    vpd_kpa = np.maximum(es_kpa * (1.0 - rh / 100.0), 0.0).astype(np.float32)
    vpd_norm = np.clip((vpd_kpa - 0.15) / (2.20 - 0.15), 0.0, 1.0)
    rh_dry = np.clip((75.0 - rh) / 55.0, 0.0, 1.0)
    dryness = (0.65 * vpd_norm + 0.35 * rh_dry).astype(np.float32)

    # 2. Empuje de viento
    wind_comp = np.clip(ws / 12.0, 0.0, 1.0).astype(np.float32)

    # 3. Alineación viento-pendiente ascendente (ladera arriba acelera propagación)
    gy_, gx_ = np.gradient(dem.astype(np.float32), spacing_m)  # fila 0 = sur -> dy > 0 hacia el norte
    slope_mag = np.hypot(gx_, gy_)
    slope_weight = np.clip(slope_mag / 0.25, 0.0, 1.0)
    dot_uphill = u * gx_ + v * gy_
    cos_uphill = np.clip(dot_uphill / (ws * slope_mag + 1e-6), 0.0, 1.0)
    slope_alignment = (cos_uphill * slope_weight * np.clip(ws / 8.0, 0.0, 1.0)).astype(np.float32)

    # 4. Máscara altitudinal (sobre 4,500–5,000 m predomina roca/glaciar sin combustible continuo)
    alt_factor = np.clip((5000.0 - dem.astype(np.float32)) / (5000.0 - 4500.0), 0.0, 1.0).astype(np.float32)

    raw_score = 100.0 * alt_factor[None] * (0.55 * dryness + 0.30 * wind_comp + 0.15 * slope_alignment)
    index = np.rint(np.clip(raw_score, 0.0, 100.0)).astype(np.int16)

    return {
        "index": index,
        "vpd_kpa": vpd_kpa,
        "wind_speed": ws,
        "dryness": dryness,
        "wind_comp": wind_comp,
        "slope_alignment": slope_alignment,
        "altitude_factor": alt_factor,
    }


def _zone_reason(rh_val: float, temp_val: float, ws_val: float, vpd_val: float, slope_val: float, alt_m: int) -> str:
    """Genera una explicación corta y verificable de los factores dominantes en la celda."""
    if alt_m >= 4800:
        return f"Zona altoandina ({alt_m} m): cobertura vegetal escasa o glaciar; riesgo atenuado por altitud."
    motivos = []
    if rh_val <= 40.0 or vpd_val >= 1.1:
        motivos.append(f"humedad baja ({rh_val:.0f} %, VPD {vpd_val:.2f} kPa)")
    elif rh_val <= 55.0:
        motivos.append(f"aire moderadamente seco ({rh_val:.0f} %)")
    if ws_val >= 5.0:
        motivos.append(f"viento elevado ({ws_val:.1f} m/s)")
    if slope_val >= 0.25:
        motivos.append("empuje ladera arriba")
    if temp_val >= 18.0:
        motivos.append(f"temperatura cálida ({temp_val:.1f} °C)")
    if not motivos:
        return f"Condiciones estables ({rh_val:.0f} % HR, {temp_val:.1f} °C, viento {ws_val:.1f} m/s)."
    return "Atención por " + ", ".join(motivos) + "."


def summarize_zones(
    fields: np.ndarray,
    times_utc: np.ndarray,
    lead_hours: np.ndarray,
    fire_out: dict[str, np.ndarray],
    static: dict[str, np.ndarray],
    zones: list[dict] | None = None,
) -> list[dict]:
    """Construye el resumen y serie temporal para las zonas de referencia (siempre en orientación row0_south)."""
    wlat = static["wrf_lats"]
    wlon = static["wrf_lons"]
    dem = static["dem"]
    idx_arr = fire_out["index"]
    ws_arr = fire_out["wind_speed"]
    vpd_arr = fire_out["vpd_kpa"]
    slope_arr = fire_out["slope_alignment"]

    summaries = []
    for z in (zones or DEFAULT_ZONES):
        r = int(np.abs(wlat - z["lat"]).argmin())
        c = int(np.abs(wlon - z["lon"]).argmin())
        alt_m = int(round(float(dem[r, c])))

        z_scores = idx_arr[:, r, c]
        peak_i = int(np.argmax(z_scores))
        peak_score = int(z_scores[peak_i])

        serie = []
        for t_idx in range(len(times_utc)):
            sc = int(z_scores[t_idx])
            tc = round(float(fields[t_idx, r, c, 1] - 273.15), 1)
            rh_v = round(float(np.clip(fields[t_idx, r, c, 0], 0.0, 100.0)), 1)
            ws_v = round(float(ws_arr[t_idx, r, c]), 1)
            serie.append(
                {
                    "lead_hours": int(lead_hours[t_idx]),
                    "valid_at_utc": to_iso_utc(str(times_utc[t_idx])),
                    "valid_at_lima": to_lima_str(str(times_utc[t_idx])),
                    "fire_index": sc,
                    "level": classify_level(sc),
                    "rh": rh_v,
                    "temp_c": tc,
                    "wind_speed": ws_v,
                    "vpd_kpa": round(float(vpd_arr[t_idx, r, c]), 2),
                }
            )

        peak_rh = float(np.clip(fields[peak_i, r, c, 0], 0.0, 100.0))
        peak_tc = float(fields[peak_i, r, c, 1] - 273.15)
        peak_ws = float(ws_arr[peak_i, r, c])
        peak_vpd = float(vpd_arr[peak_i, r, c])
        peak_sl = float(slope_arr[peak_i, r, c])

        summaries.append(
            {
                "id": z["id"],
                "nombre": z["nombre"],
                "lat": float(wlat[r]),
                "lon": float(wlon[c]),
                "row_south_idx": r,
                "col_idx": c,
                "altitud_m": alt_m,
                "fuel_masked": bool(alt_m >= 4800),
                "peak_fire_index": peak_score,
                "peak_level": classify_level(peak_score),
                "peak_valid_at_utc": to_iso_utc(str(times_utc[peak_i])),
                "peak_valid_at_lima": to_lima_str(str(times_utc[peak_i])),
                "peak_reason": _zone_reason(peak_rh, peak_tc, peak_ws, peak_vpd, peak_sl, alt_m),
                "series": serie,
            }
        )

    summaries.sort(key=lambda item: item["peak_fire_index"], reverse=True)
    return summaries
