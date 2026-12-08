"""Exporta estadísticas, climatología y pesos 00 UTC desde la data de Kaggle para inferencia en app/.

Uso (en Kaggle o local con data/ y salida de notebook_final.ipynb):
    python models/05_modelo_final/export_app_artifacts.py --data data --out models
"""
import argparse
import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

DROP_FIRST_H = 36
ROLL_H = [24, 72, 168]
FE_DIM = {"gamma": 2, "rhstar": 1, "dtr": 1, "insol": 2, "sx": 2, "le": 2}
DEFAULT_FE_UNET = ["gamma", "rhstar", "dtr", "insol", "sx", "le"]


def find_file(name: str, search_root: str | None = None) -> str:
    """Busca un archivo de data o artefacto en rutas comunes de Kaggle y del repo."""
    cands = []
    if search_root:
        cands += glob.glob(os.path.join(search_root, "**", name), recursive=True)
    cands += (
        glob.glob(f"/kaggle/input/**/{name}", recursive=True)
        + glob.glob(f"/kaggle/working/**/{name}", recursive=True)
        + glob.glob(f"data/**/{name}", recursive=True)
        + glob.glob(f"**/{name}", recursive=True)
    )
    if not cands:
        raise FileNotFoundError(f"No se encontró {name}")
    return cands[0]


def hour_clim(arr: np.ndarray, ids: np.ndarray, hours: np.ndarray) -> np.ndarray:
    """Climatología horaria (24, ...) calculada sobre los índices ids."""
    global_mean = arr[ids].mean(0)
    return np.stack(
        [arr[ids][hours[ids] == h].mean(0) if (hours[ids] == h).any() else global_mean for h in range(24)]
    ).astype(np.float32)


def interp_gfs(X: np.ndarray, glat: np.ndarray, glon: np.ndarray, wlat: np.ndarray, wlon: np.ndarray) -> np.ndarray:
    """Interpolación bilineal GFS (fila 0 = norte) -> grilla WRF (fila 0 = sur)."""
    lat_g, lon_g = np.meshgrid(wlat, wlon, indexing="ij")
    fy = (lat_g - glat[0]) / (glat[1] - glat[0])
    fx = (lon_g - glon[0]) / (glon[1] - glon[0])
    y0 = np.clip(np.floor(fy).astype(int), 0, len(glat) - 2)
    x0 = np.clip(np.floor(fx).astype(int), 0, len(glon) - 2)
    wy = (fy - y0)[..., None]
    wx = (fx - x0)[..., None]
    out = (
        (1 - wy) * (1 - wx) * X[:, y0, x0]
        + (1 - wy) * wx * X[:, y0, x0 + 1]
        + wy * (1 - wx) * X[:, y0 + 1, x0]
        + wy * wx * X[:, y0 + 1, x0 + 1]
    )
    return np.ascontiguousarray(out.astype(np.float32))


def fit_00utc_ridge(Xtr: np.ndarray, Ytr: np.ndarray, ts_tr: pd.DatetimeIndex, st: dict) -> np.ndarray:
    """Ajusta el modelo Ridge por píxel dedicado a las 00 UTC (celda_00utc.py)."""
    gl, gn, wl, wn = st["gfs_lats"], st["gfs_lons"], st["wrf_lats"], st["wrf_lons"]
    la, lo = np.meshgrid(wl, wn, indexing="ij")
    fy = (la - gl[0]) / (gl[1] - gl[0])
    fx = (lo - gn[0]) / (gn[1] - gn[0])
    y0 = np.clip(np.floor(fy).astype(int), 0, len(gl) - 2)
    x0 = np.clip(np.floor(fx).astype(int), 0, len(gn) - 2)
    wy = (fy - y0)[..., None]
    wx = (fx - x0)[..., None]

    m = np.asarray((ts_tr.hour == 0) & (ts_tr >= ts_tr[0] + pd.Timedelta(hours=DROP_FIRST_H)))
    xm = Xtr[m]
    c = [xm[:, y0, x0], xm[:, y0, x0 + 1], xm[:, y0 + 1, x0], xm[:, y0 + 1, x0 + 1]]
    b = (1 - wy) * (1 - wx) * c[0] + (1 - wy) * wx * c[1] + wy * (1 - wx) * c[2] + wy * wx * c[3]
    f = np.concatenate(c + [b, np.ones(b.shape[:3] + (1,), np.float32)], -1).astype(np.float64)
    fa = f.reshape(len(xm), -1, f.shape[-1]).transpose(1, 0, 2)
    ta = Ytr[m].reshape(len(xm), -1, 4).transpose(1, 0, 2).astype(np.float64)
    reg = np.eye(fa.shape[-1])
    reg[-1, -1] = 0.0
    w_00 = np.linalg.solve(np.einsum("pnf,png->pfg", fa, fa) + reg, np.einsum("pnf,pnv->pfv", fa, ta))
    return w_00.astype(np.float32)


def export_artifacts(data_dir: str | None, out_dir: str, params_path: str | None = None) -> Path:
    """Calcula y guarda models/stats_full.npz con las mismas estadísticas del entrenamiento FULL."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))
    from modelo.features import compute_fe_dict, insolation, rolling_feats, wind_feats  # noqa: E402

    tr = np.load(find_file("train.npz", data_dir))
    st = dict(np.load(find_file("static.npz", data_dir)))

    Xtr = tr["X"].astype(np.float32)
    Ytr = tr["Y"].astype(np.float32)
    ttr = tr["times"].astype(str)
    ts = pd.to_datetime(ttr, format="%Y%m%d%H")
    hours = ts.hour.values
    itr = np.where(ts >= ts[0] + pd.Timedelta(hours=DROP_FIRST_H))[0]

    fe_unet = list(DEFAULT_FE_UNET)
    if params_path and os.path.exists(params_path):
        params = json.loads(Path(params_path).read_text(encoding="utf-8"))
        if params.get("fe_unet"):
            fe_unet = list(params["fe_unet"])

    glat, glon, wlat, wlon = st["gfs_lats"], st["gfs_lons"], st["wrf_lats"], st["wrf_lons"]
    dem = st["dem"].astype(np.float32)
    Itr = interp_gfs(Xtr, glat, glon, wlat, wlon)

    CLIM = hour_clim(Ytr, itr, hours)
    ASD = (Ytr[itr] - CLIM[hours[itr]]).std((0, 1, 2)).astype(np.float32)
    mu_x = Xtr[itr].mean((0, 1, 2)).astype(np.float32)
    sd_x = Xtr[itr].std((0, 1, 2)).astype(np.float32)
    mu_y = Ytr[itr].mean((0, 1, 2)).astype(np.float32)
    sd_y = Ytr[itr].std((0, 1, 2)).astype(np.float32)

    WX_RAW = wind_feats(Xtr)
    wx_mu = WX_RAW[itr].mean((0, 1, 2)).astype(np.float32)
    wx_sd = (WX_RAW[itr].std((0, 1, 2)) + 1e-6).astype(np.float32)

    RX_RAW = rolling_feats(Xtr, ts, ROLL_H)
    rx_mu = RX_RAW[itr].mean((0, 1, 2)).astype(np.float32)
    rx_sd = (RX_RAW[itr].std((0, 1, 2)) + 1e-6).astype(np.float32)

    CLIMGX = hour_clim(Xtr, itr, hours)
    CLIMGI = hour_clim(Itr, itr, hours)
    Xa = Xtr - CLIMGX[hours]
    mu_xa = Xa[itr].mean((0, 1, 2)).astype(np.float32)
    sd_xa = (Xa[itr].std((0, 1, 2)) + 1e-6).astype(np.float32)

    lat_g, lon_g = np.meshgrid(wlat, wlon, indexing="ij")
    gy_, gx_ = np.gradient(dem, 3000.0)
    ins_arr = np.stack(
        [insolation(ts, lat_g, lon_g, gx_, gy_), np.mean([insolation(ts - pd.Timedelta(hours=k), lat_g, lon_g, gx_, gy_) for k in range(4)], 0)],
        axis=1,
    )
    ins_mu = ins_arr.mean((0, 2, 3)).astype(np.float32)
    ins_sd = (ins_arr.std((0, 2, 3)) + 1e-6).astype(np.float32)

    fe_dict = compute_fe_dict(Xtr, Itr, ts, dem, glat, glon, wlat, wlon)
    fe_arrs = []
    for k in fe_unet:
        a = fe_dict[k]
        a = np.broadcast_to(a[:, None, None, :], (len(Xtr), 70, 35, a.shape[-1])) if a.ndim == 2 else a
        fe_arrs.append(np.ascontiguousarray(a.transpose(0, 3, 1, 2)))
    feu_all = np.concatenate(fe_arrs, axis=1)
    feu_mu = feu_all.mean((0, 2, 3)).astype(np.float32)
    feu_sd = (feu_all.std((0, 2, 3)) + 1e-6).astype(np.float32)

    # Eje principal del viento por píxel (wind_axis de notebook_final.ipynb)
    au = Ytr[itr][..., 2] - CLIM[hours[itr]][..., 2]
    av = Ytr[itr][..., 3] - CLIM[hours[itr]][..., 3]
    cuu, cvv, cuv = (au ** 2).mean(0), (av ** 2).mean(0), (au * av).mean(0)
    th = 0.5 * np.arctan2(2 * cuv, cuu - cvv)
    CT, ST = np.cos(th).astype(np.float32), np.sin(th).astype(np.float32)

    W_00 = fit_00utc_ridge(Xtr, Ytr, ts, st)

    out_path = Path(out_dir) / "stats_full.npz"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_path,
        CLIM=CLIM,
        CLIMGX=CLIMGX,
        CLIMGI=CLIMGI,
        ASD=ASD,
        mu_x=mu_x,
        sd_x=sd_x,
        mu_xa=mu_xa,
        sd_xa=sd_xa,
        mu_y=mu_y,
        sd_y=sd_y,
        wx_mu=wx_mu,
        wx_sd=wx_sd,
        rx_mu=rx_mu,
        rx_sd=rx_sd,
        ins_mu=ins_mu,
        ins_sd=ins_sd,
        fe_unet=np.array(fe_unet),
        feu_mu=feu_mu,
        feu_sd=feu_sd,
        CT=CT,
        ST=ST,
        W_00=W_00,
        dem=dem,
        wrf_lats=wlat.astype(np.float32),
        wrf_lons=wlon.astype(np.float32),
        gfs_lats=glat.astype(np.float32),
        gfs_lons=glon.astype(np.float32),
    )
    print(f"Artefactos exportados en {out_path} ({out_path.stat().st_size / 1e6:.2f} MB) | fe_unet={fe_unet}")
    return out_path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Exportar stats_full.npz para el servicio de producto")
    ap.add_argument("--data", default="data", help="Carpeta con train.npz y static.npz")
    ap.add_argument("--out", default="models", help="Carpeta destino (donde están los .pt)")
    ap.add_argument("--params", default=None, help="Ruta opcional a params_M.json")
    args = ap.parse_args()
    export_artifacts(args.data, args.out, args.params)
