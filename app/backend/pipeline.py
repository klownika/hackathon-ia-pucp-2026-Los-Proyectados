"""
GFS (Open-Meteo) -> modelo -> reglas -> app/cache/ultimo.json

Funciona en 4 combinaciones, sin cambiar código:
  static: kaggle (app/static.npz)     | provisional (grilla aproximada + relieve Open-Meteo)
  modelo: jhon (app/modelo/predict.py) | relleno (el de ejemplo_producto.py de la plantilla)

Uso:  python app/backend/pipeline.py
"""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from gfs_forecast import LATS, LONS, get_gfs_forecast, make_windows   # noqa: E402
from backend.static_data import cargar_static                        # noqa: E402
from backend.zonas import ZONAS, pixel                                # noqa: E402
from backend.reglas import evaluar_zona                               # noqa: E402

CACHE = APP / "cache"
CACHE.mkdir(exist_ok=True)
STATIC = cargar_static()

# ---- Modelo: el de Jhon si ya existe, si no el relleno de la plantilla ----
try:
    from modelo.predict import cargar, predecir as _predecir_jhon      # contrato en la guía, Fase 1
    cargar(str(APP.parent / "models"))
    MODELO = "jhon"

    def predecir(X, times):
        return _predecir_jhon(X, times)
except Exception as e:
    from ejemplo_producto import predecir as _relleno
    MODELO = "relleno"
    print("[pipeline] uso el modelo de RELLENO de la plantilla:", type(e).__name__, e)

    def predecir(X, times):
        Xw, tw = make_windows(X, times)
        return _relleno(Xw, STATIC), tw


def a_lima(t):
    return (datetime.strptime(str(t), "%Y%m%d%H") - timedelta(hours=5)).strftime("%Y-%m-%d %H:00")


def gfs_en_punto(X, i, j):
    """Temperatura (°C) que da el GFS global en la celda de 27 km que contiene el píxel: la comparación."""
    gi = int(np.abs(LATS - STATIC["wrf_lats"][i]).argmin())
    gj = int(np.abs(LONS - STATIC["wrf_lons"][j]).argmin())
    return X[:, gi, gj, 1] - 273.15


def correr(horas=72):
    t0 = time.time()
    X, times = get_gfs_forecast(past_hours=2, forecast_hours=horas,
                                cache_path=str(CACHE / "gfs_cache.npz"), cache_max_age_h=3)
    Y, tY = predecir(X, times)
    assert Y.shape[1:] == (70, 35, 4), f"predecir() debe devolver (N,70,35,4), devolvió {Y.shape}"
    pos = {t: k for k, t in enumerate(times)}
    Xy = X[[pos[t] for t in tY]]
    np.savez_compressed(CACHE / "mapas.npz", Y=Y.astype(np.float16), tY=tY)

    zonas = {}
    for zid, z in ZONAS.items():
        i, j = pixel(STATIC, z["lat"], z["lon"])
        r = evaluar_zona(Y, tY, i, j, a_lima)
        r.update(id=zid, nombre=z["nombre"], lat=z["lat"], lon=z["lon"], altitud=int(STATIC["dem"][i, j]),
                 gfs_tmin=round(float(gfs_en_punto(Xy, i, j).min()), 1))
        zonas[zid] = r

    out = {"generado": a_lima(datetime.now(timezone.utc).strftime("%Y%m%d%H")),
           "desde": a_lima(tY[0]), "hasta": a_lima(tY[-1]), "segundos": round(time.time() - t0, 1),
           "modelo": MODELO, "static": STATIC["_origen"], "zonas": zonas}
    (CACHE / "ultimo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = correr()
    print(f"OK · modelo={o['modelo']} · static={o['static']} · {o['desde']} a {o['hasta']} · {o['segundos']} s")
    for z in o["zonas"].values():
        print(f"  {z['nombre']:8s} {z['altitud']:5d} m · GFS {z['gfs_tmin']:5.1f} °C vs modelo {z['tmin']:5.1f} °C · "
              f"alertas: {[a['tipo'] for a in z['alertas']]}")
