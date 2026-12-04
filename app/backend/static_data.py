"""
Grilla de 3 km (70x35) + relieve que usa toda la app.

- Si existe app/static.npz o data/static.npz (el de Kaggle) -> se usa ese. ES EL REAL.
- Si no existe -> se arma una grilla PROVISIONAL sobre el Callejón de Huaylas y se baja
  el relieve de la API de elevación de Open-Meteo (gratis, sin key). Se guarda en
  app/cache/static_provisional.npz para no volver a bajarlo.

Así se puede desarrollar sin acceso a Kaggle. El día que copies el static.npz real a app/,
la app lo detecta sola al reiniciar: no hay que cambiar código.
"""
import time
from pathlib import Path

import numpy as np
import requests

APP = Path(__file__).resolve().parents[1]
REALES = [APP / "static.npz", APP.parent / "data" / "static.npz"]
PROVISIONAL = APP / "cache" / "static_provisional.npz"

# Dominio aproximado (fila 0 = sur, columna 0 = oeste), ~3 km por celda.
# Solo para desarrollar: el real viene en static.npz.
LAT_SUR, LAT_NORTE = -10.25, -8.35
LON_OESTE, LON_ESTE = -78.15, -77.22
FILAS, COLS = 70, 35


def _elevacion(lats, lons):
    """DEM (70,35) en metros desde Open-Meteo. Lotes de 100 puntos por llamada."""
    LA, LO = np.meshgrid(lats, lons, indexing="ij")
    pts = list(zip(LA.astype(float).ravel().round(4).tolist(), LO.astype(float).ravel().round(4).tolist()))
    z = []
    for i in range(0, len(pts), 100):
        lote = pts[i:i + 100]
        r = requests.get("https://api.open-meteo.com/v1/elevation", timeout=30, params={
            "latitude": ",".join(str(a) for a, _ in lote),
            "longitude": ",".join(str(b) for _, b in lote)})
        r.raise_for_status()
        z += r.json()["elevation"]
        time.sleep(0.3)
    return np.array(z, dtype=np.float32).reshape(FILAS, COLS)


def _provisional():
    if PROVISIONAL.exists():
        d = dict(np.load(PROVISIONAL))
    else:
        lats = np.linspace(LAT_SUR, LAT_NORTE, FILAS).astype(np.float32)
        lons = np.linspace(LON_OESTE, LON_ESTE, COLS).astype(np.float32)
        try:
            dem = _elevacion(lats, lons)
            d = {"dem": dem, "wrf_lats": lats, "wrf_lons": lons}
            PROVISIONAL.parent.mkdir(exist_ok=True)
            np.savez_compressed(PROVISIONAL, **d)     # solo se guarda si el relieve es real
        except Exception as e:      # sin internet: relieve plano, NO se guarda; se reintenta al reiniciar
            print("[static] no pude bajar el relieve de Open-Meteo, uso relieve plano:", type(e).__name__)
            d = {"dem": np.full((FILAS, COLS), 3000, np.float32), "wrf_lats": lats, "wrf_lons": lons}
    d["_origen"] = "provisional"
    return d


def cargar_static():
    for f in REALES:
        if f.exists():
            d = dict(np.load(f))
            d["_origen"] = "kaggle"
            return d
    return _provisional()


if __name__ == "__main__":
    s = cargar_static()
    print("origen:", s["_origen"], "| dem", s["dem"].shape, f"{s['dem'].min():.0f}-{s['dem'].max():.0f} m",
          "| lat", s["wrf_lats"].min(), s["wrf_lats"].max(), "| lon", s["wrf_lons"].min(), s["wrf_lons"].max())
