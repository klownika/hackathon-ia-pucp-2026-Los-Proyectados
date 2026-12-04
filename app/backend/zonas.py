"""Zonas del usuario -> píxel de la grilla 70x35. Cambia ZONAS por las del usuario elegido."""
import numpy as np

ZONAS = {   # coordenadas aproximadas de Google Maps
    "huaraz":  {"nombre": "Huaraz",  "lat": -9.527, "lon": -77.528},
    "carhuaz": {"nombre": "Carhuaz", "lat": -9.282, "lon": -77.646},
    "yungay":  {"nombre": "Yungay",  "lat": -9.139, "lon": -77.744},
    "caraz":   {"nombre": "Caraz",   "lat": -9.048, "lon": -77.810},
    "recuay":  {"nombre": "Recuay",  "lat": -9.722, "lon": -77.456},
}


def pixel(static, lat, lon):
    """(fila, columna) del píxel más cercano. Fila 0 = sur."""
    i = int(np.abs(static["wrf_lats"] - lat).argmin())
    j = int(np.abs(static["wrf_lons"] - lon).argmin())
    return i, j
