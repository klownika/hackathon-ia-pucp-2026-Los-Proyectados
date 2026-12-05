"""Analog Ensemble (AnEn) del detalle fino (< ~18 km) del WRF, como post-proceso de una predicción.
Autocontenido: numpy + scipy.ndimage (gaussian_filter, uniform_filter).

Idea: el WRF se reinicia cada día a las 00 UTC forzado por el GFS -> para cada hora objetivo t se buscan,
para cada punto GFS que cubre el dominio WRF, los K instantes del train con la MISMA hora UTC cuyo GFS
(anomalía horaria estandarizada, lags t-6,t-3,t,t+3, vecindad 3x3 puntos GFS) más se parece.
Se promedia el detalle pasa-altos (anomalía WRF - suavizado gaussiano sigma=6 px) de esos análogos,
y se mezcla por píxel con pesos bilineales de los 4 puntos GFS vecinos.
corrección = w_v * (detalle_análogos - detalle_presente_en_P)      (P = predicción del modelo)
"""
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter

# w por variable [RH,T,U,V] ajustado en junio (fold M) sobre la U-Net v12 (media de las dos mitades)
W_DEFAULT = np.array([0.40, 0.12, 0.31, 0.42], np.float32)   # horas 03..21
W_H00 = np.array([0.93, 0.65, 0.97, 0.95], np.float32)       # hora 00 (solapa con el ridge-00h ya en producción)

def _hp(A, s):
    return A - gaussian_filter(A, sigma=(0, s, s, 0), mode='nearest')

def _hours(times):
    return np.array([int(str(t)[-2:]) for t in times])

def _lag_index(times, k):
    """índice de t-k (k>0 pasado, k<0 futuro) dentro de 'times' (YYYYMMDDHH); si falta, la hora disponible más cercana hacia t."""
    import datetime as dt
    tt = [dt.datetime.strptime(str(t), '%Y%m%d%H') for t in times]; pos = {t: i for i, t in enumerate(tt)}
    out = np.empty(len(tt), np.int64)
    for i, t in enumerate(tt):
        for l in (range(k, -1, -1) if k >= 0 else range(k, 1)):
            j = pos.get(t - dt.timedelta(hours=l))
            if j is not None: out[i] = j; break
    return out

def anen_detail(Xtr, Ytr, ttr, Xq, tq, q_rows, glat, glon, wlat, wlon,
                K=15, lags=(6, 3, 0, -3), nb=1, sigma=6.0, skip_first_h=36):
    """Xtr (Ntr,17,13,4) GFS horario del train (fila 0 = norte), Ytr (Ntr,70,35,4) WRF, ttr tiempos 'YYYYMMDDHH'.
    Xq (Nq,17,13,4), tq: secuencia GFS horaria del periodo objetivo (para los lags); q_rows: filas de Xq a predecir.
    Devuelve HA (n,70,35,4): detalle medio de los análogos (anomalía WRF vs clim horaria, pasa-altos sigma) y CLIM (24,70,35,4)."""
    Xtr = np.asarray(Xtr, np.float32); Ytr = np.asarray(Ytr, np.float32)
    times = np.concatenate([np.asarray(ttr).astype(str), np.asarray(tq).astype(str)])
    Xall = np.concatenate([Xtr, np.asarray(Xq, np.float32)]); Ntr = len(Xtr)
    hour = _hours(times)
    itr = np.arange(skip_first_h, Ntr)
    GCL = np.stack([Xall[itr[hour[itr] == h]].mean(0) for h in range(24)])
    CLIM = np.stack([Ytr[itr[hour[itr] == h]].mean(0) for h in range(24)])
    GA = Xall - GCL[hour]; GA /= GA[itr].std((0, 1, 2))
    L = [_lag_index(times, l) for l in lags]
    Fl = np.stack([GA[li] for li in L], -1)                       # (N,17,13,4,nl)
    HYa = _hp(Ytr[itr] - CLIM[hour[itr]], sigma)                  # detalle del WRF en el train
    # pesos bilineales GFS -> WRF
    LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
    fy = (LAT - glat[0]) / (glat[1] - glat[0]); fx = (LON - glon[0]) / (glon[1] - glon[0])
    y0 = np.floor(fy).astype(int); x0 = np.floor(fx).astype(int); wy = fy - y0; wx = fx - x0
    corners = []
    for gy in range(y0.min(), y0.max() + 2):
        for gx in range(x0.min(), x0.max() + 2):
            wgt = (np.where(y0 == gy, 1 - wy, 0) + np.where(y0 + 1 == gy, wy, 0)) * \
                  (np.where(x0 == gx, 1 - wx, 0) + np.where(x0 + 1 == gx, wx, 0))
            if wgt.max() > 0: corners.append((gy, gx, wgt[..., None].astype(np.float32)))
    qi = Ntr + np.asarray(q_rows)
    HA = np.zeros((len(qi),) + Ytr.shape[1:], np.float32)
    htr = hour[itr]
    for n, i in enumerate(qi):
        c = np.where(htr == hour[i])[0]
        dp = ((Fl[itr[c]] - Fl[i][None]) ** 2).sum((3, 4))
        dp = uniform_filter(dp, size=(1, 2 * nb + 1, 2 * nb + 1), mode='nearest')
        for gy, gx, wgt in corners:
            ix = c[np.argsort(dp[:, gy, gx])[:K]]
            HA[n] += wgt * HYa[ix].mean(0)
    return HA, CLIM, hour[qi]

def anen_correct(P, HA, CLIM, hq, w=W_DEFAULT, w_h00=W_H00, sigma=6.0):
    """P (n,70,35,4) predicción del modelo en las horas objetivo. Devuelve P corregida.
    w_h00=None -> no tocar la hora 00 (si ya hay un ridge-00h en producción)."""
    HP = _hp(P - CLIM[hq], sigma)
    C = HA - HP
    Wt = np.broadcast_to(np.asarray(w, np.float32), (len(P), 4)).copy()
    h0 = hq == 0
    Wt[h0] = 0 if w_h00 is None else np.asarray(w_h00, np.float32)
    return P + Wt[:, None, None, :] * C
