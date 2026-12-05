# Celda final 2: Analog Ensemble (AnEn) del detalle fino sobre submission_FULL_00utc_suave.csv (CPU, ~10 s).
# Para cada punto GFS busca los 15 instantes del train (misma hora UTC) con el GFS más parecido y usa su detalle fino del WRF.
# Junio (v12 real): +0.0024 / +0.0030 por mitad sobre el suavizado; LB +0.0006. No toca las 00 UTC ni T.
import numpy as np, pandas as pd, os, datetime as dt
from scipy.ndimage import gaussian_filter, uniform_filter
def _hp(A, s=6.0): return A - gaussian_filter(A, sigma=(0, s, s, 0), mode='nearest')
def _lagi(times, k):
    tt_ = [dt.datetime.strptime(str(t), '%Y%m%d%H') for t in times]; pos_ = {t: i for i, t in enumerate(tt_)}; out = np.empty(len(tt_), np.int64)
    for i, t in enumerate(tt_):
        for l in (range(k, -1, -1) if k >= 0 else range(k, 1)):
            j = pos_.get(t - dt.timedelta(hours=l))
            if j is not None: out[i] = j; break
    return out
_tr, _te, _st = np.load(find('train.npz')), np.load(find('test.npz')), np.load(find('static.npz'))
_Xtr, _Ytr = _tr['X'].astype(np.float32), _tr['Y'].astype(np.float32)
_times = np.concatenate([_tr['times'].astype(str), _te['times'].astype(str)]); _Xa = np.concatenate([_Xtr, _te['X'].astype(np.float32)])
_Ntr = len(_Xtr); _hr = np.array([int(t[-2:]) for t in _times]); _itr = np.arange(36, _Ntr)
_GCL = np.stack([_Xa[_itr[_hr[_itr] == h]].mean(0) for h in range(24)]); _CL = np.stack([_Ytr[_itr[_hr[_itr] == h]].mean(0) for h in range(24)])
_GA = _Xa - _GCL[_hr]; _GA /= _GA[_itr].std((0, 1, 2))
_Fl = np.stack([_GA[_lagi(_times, l)] for l in (6, 3, 0, -3)], -1)
_HY = _hp(_Ytr[_itr] - _CL[_hr[_itr]])
_gl, _gn, _wl, _wn = _st['gfs_lats'], _st['gfs_lons'], _st['wrf_lats'], _st['wrf_lons']
_LA, _LO = np.meshgrid(_wl, _wn, indexing='ij'); _fy = (_LA - _gl[0]) / (_gl[1] - _gl[0]); _fx = (_LO - _gn[0]) / (_gn[1] - _gn[0])
_y0, _x0 = np.floor(_fy).astype(int), np.floor(_fx).astype(int); _wy, _wx = _fy - _y0, _fx - _x0
_corn = []
for gy in range(_y0.min(), _y0.max() + 2):
    for gx in range(_x0.min(), _x0.max() + 2):
        w_ = (np.where(_y0 == gy, 1 - _wy, 0) + np.where(_y0 + 1 == gy, _wy, 0)) * (np.where(_x0 == gx, 1 - _wx, 0) + np.where(_x0 + 1 == gx, _wx, 0))
        if w_.max() > 0: _corn.append((gy, gx, w_[..., None].astype(np.float32)))
_df = pd.read_csv(os.path.join(OUT, 'submission_FULL_00utc_suave.csv')); _p = _df['id'].str.split('_', expand=True)
_tp = {k: i for i, k in enumerate(_te['times'].astype(str))}; _ti = _p[0].map(_tp).values; _r = _p[1].astype(int).values; _c = _p[2].astype(int).values
_rows = np.unique(_ti); _k = {t: j for j, t in enumerate(_rows)}; _tj = np.array([_k[t] for t in _ti])
_P = np.full((len(_rows), 70, 35, 4), np.nan, np.float32); _P[_tj, _r, _c] = _df[['RH', 'T', 'U', 'V']].values
_HA = np.zeros_like(_P); _htr = _hr[_itr]; _qi = _Ntr + _rows; _hq = _hr[_qi]
for n, i in enumerate(_qi):
    cc = np.where(_htr == _hr[i])[0]
    dp = uniform_filter(((_Fl[_itr[cc]] - _Fl[i][None]) ** 2).sum((3, 4)), size=(1, 3, 3), mode='nearest')
    for gy, gx, w_ in _corn: _HA[n] += w_ * _HY[cc[np.argsort(dp[:, gy, gx])[:15]]].mean(0)
_W = np.broadcast_to(np.array([0.40, 0.0, 0.22, 0.30], np.float32), (len(_P), 4)).copy(); _W[_hq == 0] = 0
_Q = _P + _W[:, None, None, :] * (_HA - _hp(_P - _CL[_hq])); _Q[..., 0] = np.clip(_Q[..., 0], 0, 100)
_df[['RH', 'T', 'U', 'V']] = np.round(_Q[_tj, _r, _c], 3)
_df.to_csv(os.path.join(OUT, 'submission_FULL_00utc_suave_anen.csv'), index=False)
print('→ submission_FULL_00utc_suave_anen.csv (LA QUE SE SUBE)')
