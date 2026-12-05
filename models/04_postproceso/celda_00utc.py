# Celda final para v12 (o cualquier notebook que ya escribió submission_FULL.csv). CPU, ~1 min.
# Hallazgo 4 dic: a las 00 UTC el WRF es casi el GFS reinicializado (campos suaves, |WRF−GFS| U/V 0.3 vs 2.4 en otras horas).
# Un ridge por píxel sobre el GFS crudo en t (4 esquinas + bilineal) da a las 00 RMSE/DENOM .21 .11 .07 .08 en junio (honesto).
# Esta celda reemplaza SOLO las horas 00 UTC de la submission por ese modelo dedicado.
import numpy as np, pandas as pd, os
_tr, _te, _st = np.load(find('train.npz')), np.load(find('test.npz')), np.load(find('static.npz'))
_Xtr, _Ytr, _Xte = _tr['X'], _tr['Y'], _te['X']
_tsr = pd.to_datetime(_tr['times'].astype(str), format='%Y%m%d%H'); _tse = pd.to_datetime(_te['times'].astype(str), format='%Y%m%d%H')
_gl, _gn, _wl, _wn = _st['gfs_lats'], _st['gfs_lons'], _st['wrf_lats'], _st['wrf_lons']
_LA, _LO = np.meshgrid(_wl, _wn, indexing='ij'); _fy = (_LA - _gl[0]) / (_gl[1] - _gl[0]); _fx = (_LO - _gn[0]) / (_gn[1] - _gn[0])
_y0 = np.clip(np.floor(_fy).astype(int), 0, len(_gl) - 2); _x0 = np.clip(np.floor(_fx).astype(int), 0, len(_gn) - 2)
_wy, _wx = (_fy - _y0)[..., None], (_fx - _x0)[..., None]
def _F(X):
    c = [X[:, _y0, _x0], X[:, _y0, _x0 + 1], X[:, _y0 + 1, _x0], X[:, _y0 + 1, _x0 + 1]]
    b = (1 - _wy) * (1 - _wx) * c[0] + (1 - _wy) * _wx * c[1] + _wy * (1 - _wx) * c[2] + _wy * _wx * c[3]
    f = np.concatenate(c + [b, np.ones(b.shape[:3] + (1,), np.float32)], -1).astype(np.float64)
    return f.reshape(len(X), -1, f.shape[-1]).transpose(1, 0, 2)
_m = np.asarray((_tsr.hour == 0) & (_tsr >= _tsr[0] + pd.Timedelta(hours=36)))
_Fa = _F(_Xtr[_m]); _Ta = _Ytr[_m].reshape(_m.sum(), -1, 4).transpose(1, 0, 2).astype(np.float64)
_R = np.eye(_Fa.shape[-1]); _R[-1, -1] = 0
_W = np.linalg.solve(np.einsum('pnf,png->pfg', _Fa, _Fa) + _R, np.einsum('pnf,pnv->pfv', _Fa, _Ta))
_i0 = np.where(_tse.hour == 0)[0]
_P0 = np.einsum('pnf,pfv->pnv', _F(_Xte[_i0]), _W).transpose(1, 0, 2).reshape(len(_i0), 70, 35, 4)
_P0[..., 0] = np.clip(_P0[..., 0], 0, 100)
for _name in ['submission_FULL.csv']:
    _p = os.path.join(OUT, _name); _s = pd.read_csv(_p); _q = _s['id'].str.split('_', expand=True)
    _tp = {k: i for i, k in enumerate(_te['times'].astype(str))}; _ti = _q[0].map(_tp).values
    _sel = _tse.hour.values[_ti] == 0; _k = {t: j for j, t in enumerate(_i0)}
    _v = _P0[[_k[t] for t in _ti[_sel]], _q[1].astype(int).values[_sel], _q[2].astype(int).values[_sel]]
    _s.loc[_sel, ['RH', 'T', 'U', 'V']] = np.round(_v, 3)
    _s.to_csv(os.path.join(OUT, 'submission_FULL_00utc.csv'), index=False)
    print(_name, '→ submission_FULL_00utc.csv · filas reemplazadas', int(_sel.sum()))
