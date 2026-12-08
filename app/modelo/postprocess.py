"""Postprocesamiento de inferencia: mezcla t±1, encogimiento por escala, Ridge 00 UTC y suavizado U/V."""
from __future__ import annotations

import numpy as np

FIX_AUX = np.array([0.0, 0.0, 0.25, 0.25], dtype=np.float32)
FIX_SHRINK = {"RH": [1.0, 1.0, 1.0], "T": [1.2, 1.2, 0.95], "W": [1.1] * 6}
SIGMA_BANDS = 6.0
SMOOTH_ALPHA = np.array([0.0, 0.0, 0.20, 0.24], dtype=np.float32)


def _gblur(arr: np.ndarray, sigma: float = SIGMA_BANDS) -> np.ndarray:
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    p1 = np.pad(arr, ((0, 0), (r, r), (0, 0)), mode="edge")
    a1 = sum(k[i] * p1[:, i : i + arr.shape[1]] for i in range(2 * r + 1))
    p2 = np.pad(a1, ((0, 0), (0, 0), (r, r)), mode="edge")
    return sum(k[i] * p2[:, :, i : i + arr.shape[2]] for i in range(2 * r + 1))


def _bands(arr: np.ndarray) -> list[np.ndarray]:
    m = arr.mean((1, 2), keepdims=True)
    r = arr - m
    g = _gblur(r, SIGMA_BANDS)
    return [np.broadcast_to(m, arr.shape), g, r - g]


def apply_bands(P: np.ndarray, hours: np.ndarray, stats: dict[str, np.ndarray], shrink: dict | None = None) -> np.ndarray:
    """Aplica el encogimiento fijo por banda espacial y eje del valle (v12)."""
    sb = shrink or FIX_SHRINK
    clim = stats["CLIM"]
    ct, st = stats["CT"], stats["ST"]
    base = clim[hours]
    anom = P - base

    al = ct * anom[..., 2] + st * anom[..., 3]
    ac = -st * anom[..., 2] + ct * anom[..., 3]
    bal, bac = _bands(al), _bands(ac)
    wu = [ct * b for b in bal] + [-st * b for b in bac]
    wv = [st * b for b in bal] + [ct * b for b in bac]

    q = P.copy()
    q[..., 0] = base[..., 0] + sum(b * x for b, x in zip(sb["RH"], _bands(anom[..., 0])))
    q[..., 1] = base[..., 1] + sum(b * x for b, x in zip(sb["T"], _bands(anom[..., 1])))
    q[..., 2] = base[..., 2] + sum(b * x for b, x in zip(sb["W"], wu))
    q[..., 3] = base[..., 3] + sum(b * x for b, x in zip(sb["W"], wv))
    q[..., 0] = np.clip(q[..., 0], 0.0, 100.0)
    return q.astype(np.float32)


def apply_00utc_ridge(P: np.ndarray, X_target: np.ndarray, hours: np.ndarray, stats: dict[str, np.ndarray]) -> np.ndarray:
    """Reemplaza las horas 00 UTC con el Ridge dedicado sobre GFS crudo (celda_00utc.py)."""
    idx0 = np.where(hours == 0)[0]
    if len(idx0) == 0 or "W_00" not in stats:
        return P
    gl, gn = stats["gfs_lats"], stats["gfs_lons"]
    wl, wn = stats["wrf_lats"], stats["wrf_lons"]
    la, lo = np.meshgrid(wl, wn, indexing="ij")
    fy = (la - gl[0]) / (gl[1] - gl[0])
    fx = (lo - gn[0]) / (gn[1] - gn[0])
    y0 = np.clip(np.floor(fy).astype(int), 0, len(gl) - 2)
    x0 = np.clip(np.floor(fx).astype(int), 0, len(gn) - 2)
    wy = (fy - y0)[..., None]
    wx = (fx - x0)[..., None]

    x00 = X_target[idx0]
    c = [x00[:, y0, x0], x00[:, y0, x0 + 1], x00[:, y0 + 1, x0], x00[:, y0 + 1, x0 + 1]]
    b = (1 - wy) * (1 - wx) * c[0] + (1 - wy) * wx * c[1] + wy * (1 - wx) * c[2] + wy * wx * c[3]
    f = np.concatenate(c + [b, np.ones(b.shape[:3] + (1,), np.float32)], -1).astype(np.float64)
    fa = f.reshape(len(x00), -1, f.shape[-1]).transpose(1, 0, 2)
    p0 = np.einsum("pnf,pfv->pnv", fa, stats["W_00"]).transpose(1, 0, 2).reshape(len(idx0), 70, 35, 4)
    p0[..., 0] = np.clip(p0[..., 0], 0.0, 100.0)

    out = P.copy()
    out[idx0] = p0.astype(np.float32)
    return out


def smooth_wind(P: np.ndarray, hours: np.ndarray, alpha: np.ndarray = SMOOTH_ALPHA, k: int = 3) -> np.ndarray:
    """Suavizado parcial espacial (caja 7x7) de U y V sin tocar las 00 UTC (celda_suavizado_viento.py)."""
    zp = np.pad(P.astype(np.float64), ((0, 0), (k, k), (k, k), (0, 0)), mode="edge")
    s = zp.cumsum(1).cumsum(2)
    s = np.pad(s, ((0, 0), (1, 0), (1, 0), (0, 0)))
    h, w = P.shape[1], P.shape[2]
    win = 2 * k + 1
    box = ((s[:, win : win + h, win : win + w] - s[:, :h, win : win + w] - s[:, win : win + h, :w] + s[:, :h, :w]) / (win ** 2)).astype(P.dtype)
    q = P - alpha * (P - box)
    m0 = hours == 0
    if m0.any():
        q[m0] = P[m0]
    return q.astype(np.float32)
