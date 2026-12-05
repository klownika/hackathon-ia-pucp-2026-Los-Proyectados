"""Post-proceso: suavizado espacial parcial de U y V de la U-Net v12.
Q = P - alpha_v * (P - box_{(2k+1)x(2k+1)}(P)), relleno 'edge'. alpha ajustado en junio (fold M):
U 0.20, V 0.24, k=3 (caja 7x7 = 21 km). RH y T sin tocar. Solo numpy."""
import numpy as np
ALPHA = (0.0, 0.0, 0.20, 0.24)   # RH, T, U, V

def box(Z, k=3):
    """Media en caja (2k+1)^2 sobre ejes 1,2 de Z (n,70,35,c), borde replicado."""
    Zp = np.pad(Z.astype(np.float64), ((0, 0), (k, k), (k, k), (0, 0)), mode='edge')
    S = Zp.cumsum(1).cumsum(2); S = np.pad(S, ((0, 0), (1, 0), (1, 0), (0, 0)))
    n, H, W = Z.shape[0], Z.shape[1], Z.shape[2]; w = 2 * k + 1
    out = S[:, w:w + H, w:w + W] - S[:, :H, w:w + W] - S[:, w:w + H, :W] + S[:, :H, :W]
    return (out / w ** 2).astype(Z.dtype)

def suavizar(P, alpha=ALPHA, k=3, hours=None, skip_hours=()):
    """P: (n,70,35,4) en orden RH,T,U,V. hours: (n,) horas UTC opcional; skip_hours: horas a no tocar (p.ej. (0,))."""
    a = np.asarray(alpha, P.dtype)
    Q = P - a * (P - box(P, k))
    if hours is not None and len(skip_hours):
        m = np.isin(hours, skip_hours); Q[m] = P[m]
    return Q

def suavizar_csv(src, dst, alpha=ALPHA, k=3, skip_hours=()):
    """Aplica a un submission (id = YYYYMMDDHH_fila_col, columnas RH,T,U,V)."""
    import pandas as pd
    df = pd.read_csv(src); p = df['id'].str.split('_', expand=True)
    t, r, c = p[0].values, p[1].astype(int).values, p[2].astype(int).values
    ut, ti = np.unique(t, return_inverse=True)
    P = np.full((len(ut), r.max() + 1, c.max() + 1, 4), np.nan)
    P[ti, r, c] = df[['RH', 'T', 'U', 'V']].values
    assert not np.isnan(P).any(), 'rejilla incompleta'
    hrs = np.array([int(s[-2:]) for s in ut])
    Q = suavizar(P, alpha, k, hrs, skip_hours)
    df[['RH', 'T', 'U', 'V']] = np.round(Q[ti, r, c], 3)
    df.to_csv(dst, index=False); return df
