# Celda final (después de la celda 00 UTC). Suavizado espacial parcial de U y V (caja 7x7 ≈ 21 km), sin tocar las 00 UTC.
# Validado con la v12 real en junio: +0.0037 (mitad 1 +0.0046, mitad 2 +0.0028), estable con caja 5–9 y α 0.2–0.3.
import numpy as np, pandas as pd, os
def _box(Z, k=3):
    Zp = np.pad(Z.astype(np.float64), ((0, 0), (k, k), (k, k), (0, 0)), mode='edge')
    S = Zp.cumsum(1).cumsum(2); S = np.pad(S, ((0, 0), (1, 0), (1, 0), (0, 0)))
    H, W = Z.shape[1], Z.shape[2]; w = 2 * k + 1
    return ((S[:, w:w + H, w:w + W] - S[:, :H, w:w + W] - S[:, w:w + H, :W] + S[:, :H, :W]) / w ** 2).astype(Z.dtype)
_df = pd.read_csv(os.path.join(OUT, 'submission_FULL_00utc.csv')); _p = _df['id'].str.split('_', expand=True)
_t, _r, _c = _p[0].values, _p[1].astype(int).values, _p[2].astype(int).values
_ut, _ti = np.unique(_t, return_inverse=True)
_P = np.full((len(_ut), 70, 35, 4), np.nan); _P[_ti, _r, _c] = _df[['RH', 'T', 'U', 'V']].values
_Q = _P - np.array([0, 0, 0.20, 0.24]) * (_P - _box(_P))
_h0 = np.array([s[-2:] == '00' for s in _ut]); _Q[_h0] = _P[_h0]            # las 00 UTC ya vienen del modelo dedicado
_df[['RH', 'T', 'U', 'V']] = np.round(_Q[_ti, _r, _c], 3)
_df.to_csv(os.path.join(OUT, 'submission_FULL_00utc_suave.csv'), index=False)
print('→ submission_FULL_00utc_suave.csv (U, V suavizados; RH, T y 00 UTC sin cambio)')
