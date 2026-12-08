"""Arquitectura U-Net (v12) y extracción de características idéntica a notebook_final.ipynb."""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

FUTURE = [-1, -2, -3]
LAGS = [24, 12, 5, 4, 3, 2, 1, 0] + FUTURE
L = len(LAGS)
T0 = LAGS.index(0)
LIN_IDX = [LAGS.index(l) for l in [3, 1, 0, -1, -3]]
ROLL_H = [24, 72, 168]
NR = 3 * len(ROLL_H)
NC = 16
NF = 3  # salidas auxiliares [t-1, t, t+1]
KC = 1
FR = [-1, 0, 1]
KX = 3
CG = 4 * L + 3 + NR
FE_DIM = {"gamma": 2, "rhstar": 1, "dtr": 1, "insol": 2, "sx": 2, "le": 2}


class Block(nn.Module):
    """Bloque residual con GroupNorm y modulación FiLM condicionada por contexto GFS/hora."""

    def __init__(self, cin: int, cout: int, zdim: int, dropout: float = 0.05) -> None:
        super().__init__()
        self.c1 = nn.Conv2d(cin, cout, 3, padding=1)
        self.n1 = nn.GroupNorm(8, cout)
        self.c2 = nn.Conv2d(cout, cout, 3, padding=1)
        self.n2 = nn.GroupNorm(8, cout)
        self.film = nn.Linear(zdim, 2 * cout)
        self.skip = nn.Conv2d(cin, cout, 1) if cin != cout else nn.Identity()
        self.drop = nn.Dropout2d(dropout)

    def forward(self, x: torch.Tensor, z: torch.Tensor) -> torch.Tensor:
        h = self.drop(F.gelu(self.n1(self.c1(x))))
        s, b = self.film(z)[..., None, None].chunk(2, 1)
        h = self.n2(self.c2(h)) * (1 + s) + b
        return F.gelu(h + self.skip(x))


class UNet(nn.Module):
    """U-Net v12 con contexto regional GFS (`coarse`), mapa por píxel y cabeza lineal."""

    def __init__(
        self,
        cin: int,
        w: int = 64,
        zdim: int = 128,
        n_static: int = 8,
        coarse: bool = True,
        cg: int = CG,
        opt: dict | None = None,
        sgrid: torch.Tensor | None = None,
    ) -> None:
        super().__init__()
        self.coarse = coarse
        self.opt = dict(opt or {"coarse": True, "insol": True, "fe": True, "lin": True})
        if sgrid is not None:
            self.register_buffer("_sgrid", sgrid, persistent=False)
        else:
            self._sgrid = None
        self.emb = nn.Parameter(torch.zeros(1, n_static, 70, 35))
        self.genc = nn.Sequential(
            nn.Conv2d(cg, 64, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(64, 64, 3, stride=2, padding=1),
            nn.GELU(),
            nn.Conv2d(64, 64, 3, padding=1),
            nn.GELU(),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
        )
        self.zmlp = nn.Sequential(
            nn.Linear(64 + 2 + 2 * bool(self.opt.get("dry")), zdim),
            nn.GELU(),
            nn.Linear(zdim, zdim),
        )
        if coarse:
            self.cenc = nn.Sequential(
                nn.Conv2d(cg, 64, 3, padding=1),
                nn.GELU(),
                nn.Conv2d(64, 64, 3, padding=1),
                nn.GELU(),
                nn.Conv2d(64, 64, 3, padding=2, dilation=2),
                nn.GELU(),
                nn.Conv2d(64, NC, 1),
            )
        c = cin + n_static + (NC if coarse else 0)
        self.e1 = Block(c, w, zdim)
        self.e2 = Block(w, 2 * w, zdim)
        self.e3 = Block(2 * w, 4 * w, zdim)
        self.mid = Block(4 * w, 4 * w, zdim)
        self.d3 = Block(8 * w, 2 * w, zdim)
        self.d2 = Block(4 * w, w, zdim)
        self.d1 = Block(2 * w, w, zdim)
        self.up3 = nn.ConvTranspose2d(4 * w, 4 * w, 2, 2)
        self.up2 = nn.ConvTranspose2d(2 * w, 2 * w, 2, 2)
        self.up1 = nn.ConvTranspose2d(w, w, 2, 2)
        self.head_th = nn.Sequential(nn.Conv2d(w, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, 2 * NF, 1))
        self.head_uv = nn.Sequential(nn.Conv2d(w, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, 2 * NF, 1))
        if self.opt.get("lin"):
            self.lin = nn.Parameter(torch.zeros(NF, 4, len(LIN_IDX), 70, 35))
        if self.opt.get("linx"):
            self.linx = nn.Parameter(torch.zeros(NF, 4, 4 + KX, 70, 35))

    def forward(self, x: torch.Tensor, xg: torch.Tensor, hh: torch.Tensor, sgrid: torch.Tensor | None = None) -> torch.Tensor:
        B = x.shape[0]
        x0 = x[:, : 4 * L]
        xk = x[:, -KX:]
        z = self.zmlp(torch.cat([self.genc(xg), hh], 1))
        parts = [x, self.emb.expand(B, -1, -1, -1)]
        if self.coarse:
            sg = sgrid if sgrid is not None else self._sgrid
            if sg is None:
                raise ValueError("sgrid es obligatorio cuando coarse=True")
            parts.append(F.grid_sample(self.cenc(xg), sg.expand(B, -1, -1, -1), mode="bilinear", align_corners=True))
        x = torch.cat(parts, 1)
        x = F.pad(x, (0, 5, 0, 2), mode="replicate")
        e1 = self.e1(x, z)
        e2 = self.e2(F.max_pool2d(e1, 2), z)
        e3 = self.e3(F.max_pool2d(e2, 2), z)
        m = self.mid(F.max_pool2d(e3, 2), z)
        d3 = self.d3(torch.cat([self.up3(m), e3], 1), z)
        d2 = self.d2(torch.cat([self.up2(d3), e2], 1), z)
        d1 = self.d1(torch.cat([self.up1(d2), e1], 1), z)
        th = self.head_th(d1)[:, :, :70, :35].reshape(B, NF, 2, 70, 35)
        uv = self.head_uv(d1)[:, :, :70, :35].reshape(B, NF, 2, 70, 35)
        out = torch.cat([th, uv], 2).permute(0, 3, 4, 1, 2)
        if self.opt.get("lin"):
            gsel = x0.reshape(B, L, 4, 70, 35)[:, LIN_IDX]
            out = out + torch.einsum("blvyx,fvlyx->byxfv", gsel, self.lin)
        if self.opt.get("linx"):
            zx = torch.cat([x0.reshape(B, L, 4, 70, 35)[:, T0], xk], 1)
            out = out + torch.einsum("bkyx,fvkyx->byxfv", zx, self.linx)
        return out


def lag_index(ts: pd.DatetimeIndex, lags: list[int]) -> np.ndarray:
    """Para cada hora en ts, devuelve el índice de t-lag (o la hora disponible más cercana hacia t)."""
    pos = {k: i for i, k in enumerate(ts)}
    idx = np.empty((len(ts), len(lags)), dtype=np.int64)
    for i, k in enumerate(ts):
        for j, lag in enumerate(lags):
            cand = None
            seq = range(lag, -1, -1) if lag >= 0 else range(lag, 1)
            for l in seq:
                cand = pos.get(k - pd.Timedelta(hours=l))
                if cand is not None:
                    break
            idx[i, j] = cand if cand is not None else i
    return idx


def interp_gfs_to_wrf(X: np.ndarray, glat: np.ndarray, glon: np.ndarray, wlat: np.ndarray, wlon: np.ndarray) -> np.ndarray:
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


def wind_feats(X: np.ndarray) -> np.ndarray:
    """Rapidez, divergencia y vorticidad sobre la grilla GFS (fila 0 = norte)."""
    u, v = X[..., 2], X[..., 3]
    du_dx, dv_dx = np.gradient(u, axis=2), np.gradient(v, axis=2)
    du_dy, dv_dy = -np.gradient(u, axis=1), -np.gradient(v, axis=1)
    return np.stack([np.hypot(u, v), du_dx + dv_dy, dv_dx - du_dy], -1).astype(np.float32)


def rolling_feats(X: np.ndarray, ts: pd.DatetimeIndex, roll_h: list[int] = ROLL_H) -> np.ndarray:
    """Medias móviles hacia atrás de RH, T y velocidad del viento."""
    base = np.concatenate([X[..., :2], np.hypot(X[..., 2], X[..., 3])[..., None]], -1).reshape(len(X), -1)
    df = pd.DataFrame(base, index=ts)
    outs = [df.rolling(f"{h}h", min_periods=1).mean().values for h in roll_h]
    return np.stack(outs, -1).reshape(len(X), 17, 13, 3 * len(roll_h)).astype(np.float32)


def _sun_vec(tsx: pd.DatetimeIndex, lat_g: np.ndarray, lon_g: np.ndarray):
    doy = tsx.day_of_year.values
    hr = tsx.hour.values + tsx.minute.values / 60.0
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365.0)
    om = np.radians(15.0 * (hr[:, None, None] + lon_g[None] / 15.0 - 12.0))
    la = np.radians(lat_g)[None]
    d = dec[:, None, None]
    return (
        -np.cos(d) * np.sin(om),
        np.cos(la) * np.sin(d) - np.sin(la) * np.cos(d) * np.cos(om),
        np.sin(la) * np.sin(d) + np.cos(la) * np.cos(d) * np.cos(om),
    )


def insolation(tsx: pd.DatetimeIndex, lat_g: np.ndarray, lon_g: np.ndarray, gx_: np.ndarray, gy_: np.ndarray) -> np.ndarray:
    """Insolación de cielo despejado proyectada sobre la normal de cada ladera."""
    nrm = np.sqrt(1.0 + gx_ ** 2 + gy_ ** 2)
    ne, nn, nu = -gx_ / nrm, -gy_ / nrm, 1.0 / nrm
    e, n, u = _sun_vec(tsx, lat_g, lon_g)
    return (np.clip(e * ne + n * nn + u * nu, 0.0, None) * (u > 0)).astype(np.float32)


def _ins_terrain(tsx: pd.DatetimeIndex, lat_g: np.ndarray, lon_g: np.ndarray, gx_: np.ndarray, gy_: np.ndarray) -> np.ndarray:
    nrm = np.sqrt(1.0 + gx_ ** 2 + gy_ ** 2)
    ne, nn, nu = -gx_ / nrm, -gy_ / nrm, 1.0 / nrm
    e, n, u = _sun_vec(tsx, lat_g, lon_g)
    return (np.clip(e * ne + n * nn + u * nu, 0.0, None) * (u > 0) - np.clip(u, 0.0, None)).astype(np.float32)


def compute_fe_dict(
    Xall: np.ndarray,
    Iall: np.ndarray,
    ts: pd.DatetimeIndex,
    dem: np.ndarray,
    glat: np.ndarray,
    glon: np.ndarray,
    wlat: np.ndarray,
    wlon: np.ndarray,
) -> dict[str, np.ndarray]:
    """Calcula las features físico-topográficas diarias definidas en notebook_final.ipynb."""
    fe: dict[str, np.ndarray] = {}
    n_steps = len(Xall)
    lat_g, lon_g = np.meshgrid(wlat, wlon, indexing="ij")
    fy = (lat_g - glat[0]) / (glat[1] - glat[0])
    fx = (lon_g - glon[0]) / (glon[1] - glon[0])
    gy_, gx_ = np.gradient(dem, 3000.0)
    rr, cc = np.meshgrid(np.arange(70), np.arange(35), indexing="ij")

    toff = 273.15 if float(Xall[..., 1].mean()) > 100.0 else 0.0

    def es(tc: np.ndarray) -> np.ndarray:
        return 6.112 * np.exp(17.67 * tc / (tc + 243.5))

    gi = np.clip(np.rint(fy).astype(int), 0, len(glat) - 1)
    gj = np.clip(np.rint(fx).astype(int), 0, len(glon) - 1)
    zc = np.full((len(glat), len(glon)), np.nan)
    cnt = np.zeros_like(zc)
    for a, b2 in set(zip(gi.ravel().tolist(), gj.ravel().tolist())):
        m = (gi == a) & (gj == b2)
        zc[a, b2] = dem[m].mean()
        cnt[a, b2] = m.sum()
    ok = cnt >= 40
    if ok.sum() >= 4 and np.ptp(zc[ok]) > 300:
        g_rate = np.linalg.lstsq(np.c_[zc[ok] / 1e3, np.ones(ok.sum())], Xall[:, ok, 1].T, rcond=None)[0][0]
    else:
        g_rate = np.full(n_steps, -6.5)
    g_rate = np.clip(0.5 * g_rate - 3.25, -10.0, -3.0).astype(np.float32)
    fe["gamma"] = np.stack([g_rate, pd.Series(g_rate, index=ts).rolling("24h", min_periods=1).mean().values], 1).astype(np.float32)

    dz = ((dem - zc[gi, gj]) / 1e3).astype(np.float32)
    tc0 = Iall[..., 1] - toff
    ts_ = tc0 + g_rate[:, None, None] * dz
    fe["rhstar"] = np.clip(np.clip(Iall[..., 0], 0, 100) * es(tc0) * np.exp(-dz / 2.5) / es(ts_), 0, 100)[..., None].astype(np.float32)

    tdf = pd.DataFrame(Xall[..., 1].reshape(n_steps, -1), index=ts)
    dtr_gfs = (tdf.rolling("24h", min_periods=1).max().values - tdf.rolling("24h", min_periods=1).min().values).reshape(n_steps, 17, 13, 1)
    fe["dtr"] = interp_gfs_to_wrf(dtr_gfs.astype(np.float32), glat, glon, wlat, wlon)

    fe["insol"] = np.stack(
        [
            _ins_terrain(ts, lat_g, lon_g, gx_, gy_),
            np.mean([_ins_terrain(ts - pd.Timedelta(hours=k), lat_g, lon_g, gx_, gy_) for k in range(4)], 0),
        ],
        -1,
    ).astype(np.float32)

    def bil(z: np.ndarray, r: np.ndarray, c: np.ndarray) -> np.ndarray:
        r = np.clip(r, 0, z.shape[0] - 1)
        c = np.clip(c, 0, z.shape[1] - 1)
        r0 = np.minimum(np.floor(r).astype(int), z.shape[0] - 2)
        c0 = np.minimum(np.floor(c).astype(int), z.shape[1] - 2)
        wr, wc = r - r0, c - c0
        return (1 - wr) * (1 - wc) * z[r0, c0] + (1 - wr) * wc * z[r0, c0 + 1] + wr * (1 - wc) * z[r0 + 1, c0] + wr * wc * z[r0 + 1, c0 + 1]

    def sx_bank(dkm: float, nd: int = 16) -> np.ndarray:
        s_arr = np.zeros((nd, 70, 35), np.float32)
        for k in range(nd):
            th = 2 * np.pi * k / nd
            de, dn = np.sin(th), np.cos(th)
            best = np.full((70, 35), -np.pi / 2)
            for stp in np.arange(0.5, dkm / 3 + 1e-9, 0.5):
                r, c = rr + stp * dn, cc + stp * de
                inb = (r >= 0) & (r <= 69) & (c >= 0) & (c <= 34)
                best = np.where(inb, np.maximum(best, np.arctan((bil(dem, r, c) - dem) / (stp * 3e3))), best)
            s_arr[k] = np.where(best == -np.pi / 2, 0.0, best)
        return s_arr

    wd = (np.degrees(np.arctan2(-Iall[..., 2], -Iall[..., 3])) % 360.0) / 22.5
    k0 = np.floor(wd).astype(int) % 16
    wf = (wd - np.floor(wd)).astype(np.float32)
    outs = []
    for dkm in (9, 30):
        sb = sx_bank(dkm)
        outs.append((1 - wf) * sb[k0, rr[None], cc[None]] + wf * sb[(k0 + 1) % 16, rr[None], cc[None]])
    fe["sx"] = np.stack(outs, -1).astype(np.float32)

    def liston_elder(u: np.ndarray, v: np.ndarray):
        sh = lambda dy, dx: np.pad(dem, 3, mode="edge")[3 + dy : 73 + dy, 3 + dx : 38 + dx]
        e3 = 3 * 3e3
        oc = 0.25 * (
            (dem - (sh(3, 0) + sh(-3, 0)) / 2) / (2 * e3)
            + (dem - (sh(0, 3) + sh(0, -3)) / 2) / (2 * e3)
            + (dem - (sh(3, 3) + sh(-3, -3)) / 2) / (np.sqrt(2) * 2 * e3)
            + (dem - (sh(3, -3) + sh(-3, 3)) / 2) / (np.sqrt(2) * 2 * e3)
        )
        oc = 0.5 * oc / (np.abs(oc).max() + 1e-9)
        beta = np.arctan(np.hypot(gx_, gy_))
        xi = np.arctan2(-gx_, -gy_)
        th = np.arctan2(-u, -v)
        os_ = 0.5 * beta * np.cos(th - xi) / (beta.max() + 1e-9)
        w_f = 1.0 + 0.5 * os_ + 0.5 * oc
        th2 = th - 0.5 * os_ * np.sin(2 * (xi - th))
        sp = np.hypot(u, v)
        return -w_f * sp * np.sin(th2), -w_f * sp * np.cos(th2)

    fe["le"] = np.stack(liston_elder(Iall[..., 2], Iall[..., 3]), -1).astype(np.float32)
    return fe


def build_static_tensors(stats: dict[str, np.ndarray], device: str) -> dict[str, torch.Tensor]:
    """Construye los tensores estáticos normalizados idénticos a notebook_final.ipynb."""
    dem = stats["dem"].astype(np.float32)
    glat, glon = stats["gfs_lats"].astype(np.float32), stats["gfs_lons"].astype(np.float32)
    wlat, wlon = stats["wrf_lats"].astype(np.float32), stats["wrf_lons"].astype(np.float32)

    d_t = torch.tensor(dem)[None, None]

    def box(x: torch.Tensor, k: int) -> torch.Tensor:
        return F.avg_pool2d(F.pad(x, (k // 2,) * 4, mode="replicate"), k, stride=1)

    gy_, gx_ = np.gradient(dem, 3000.0)
    lap = (box(d_t, 3) - d_t)[0, 0].numpy()
    tpi = [(d_t - box(d_t, k))[0, 0].numpy() for k in (5, 11, 21)]
    latn, lonn = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 35), indexing="ij")
    asp = np.arctan2(gx_, gy_)
    rr, cc = np.meshgrid(np.arange(70), np.arange(35), indexing="ij")
    border = np.minimum.reduce([rr, 69 - rr, cc, 34 - cc])
    st_arr = np.stack([dem, gy_, gx_, np.hypot(gx_, gy_), np.sin(asp), np.cos(asp), lap, *tpi, latn, lonn, np.minimum(border, 7)]).astype(np.float32)
    st_arr = (st_arr - st_arr.mean((1, 2), keepdims=True)) / (st_arr.std((1, 2), keepdims=True) + 1e-6)

    lat_g, lon_g = np.meshgrid(wlat, wlon, indexing="ij")
    sx = (lon_g - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
    sy = (lat_g - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
    return {
        "STATIC": torch.tensor(st_arr, dtype=torch.float32, device=device),
        "GX": torch.tensor(gx_ / (np.abs(gx_).std() + 1e-6), dtype=torch.float32, device=device),
        "GY": torch.tensor(gy_ / (np.abs(gy_).std() + 1e-6), dtype=torch.float32, device=device),
        "SGRID": torch.tensor(np.stack([sx, sy], -1)[None], dtype=torch.float32, device=device),
        "lat_g": lat_g,
        "lon_g": lon_g,
        "gx_raw": gx_,
        "gy_raw": gy_,
    }


def prepare_inference_tensors(
    X: np.ndarray,
    times: np.ndarray,
    stats: dict[str, np.ndarray],
    static_tensors: dict[str, torch.Tensor],
    device: str,
) -> dict[str, object]:
    """Prepara las entradas normalizadas de la U-Net para una secuencia GFS (H, 17, 13, 4)."""
    ts = pd.to_datetime(np.asarray(times).astype(str), format="%Y%m%d%H")
    hours = ts.hour.values
    pos = {k: i for i, k in enumerate(ts)}

    glat, glon = stats["gfs_lats"], stats["gfs_lons"]
    wlat, wlon = stats["wrf_lats"], stats["wrf_lons"]
    dem = stats["dem"].astype(np.float32)
    Iall = interp_gfs_to_wrf(X, glat, glon, wlat, wlon)

    wx_raw = wind_feats(X)
    wx = (wx_raw - stats["wx_mu"]) / stats["wx_sd"]
    wi = interp_gfs_to_wrf(wx, glat, glon, wlat, wlon)

    rx_raw = rolling_feats(X, ts, ROLL_H)
    rx = (rx_raw - stats["rx_mu"]) / stats["rx_sd"]
    ri = interp_gfs_to_wrf(rx, glat, glon, wlat, wlon)

    xa = X - stats["CLIMGX"][hours]
    ia = Iall - stats["CLIMGI"][hours]
    i_t = torch.tensor((ia - stats["mu_xa"]) / stats["sd_xa"], dtype=torch.float32, device=device)
    x_t = torch.tensor((xa - stats["mu_xa"]) / stats["sd_xa"], dtype=torch.float32, device=device)
    i_abs = torch.tensor((Iall - stats["mu_x"]) / stats["sd_x"], dtype=torch.float32, device=device)

    lat_g, lon_g = static_tensors["lat_g"], static_tensors["lon_g"]
    gx_raw, gy_raw = static_tensors["gx_raw"], static_tensors["gy_raw"]
    ins_arr = np.stack(
        [insolation(ts, lat_g, lon_g, gx_raw, gy_raw), np.mean([insolation(ts - pd.Timedelta(hours=k), lat_g, lon_g, gx_raw, gy_raw) for k in range(4)], 0)],
        axis=1,
    )
    ins_t = torch.tensor((ins_arr - stats["ins_mu"][None, :, None, None]) / stats["ins_sd"][None, :, None, None], dtype=torch.float32, device=device)

    fe_unet = [str(k) for k in stats["fe_unet"].tolist()]
    fe_dict = compute_fe_dict(X, Iall, ts, dem, glat, glon, wlat, wlon)
    fe_arrs = []
    for k in fe_unet:
        a = fe_dict[k]
        a = np.broadcast_to(a[:, None, None, :], (len(X), 70, 35, a.shape[-1])) if a.ndim == 2 else a
        fe_arrs.append(np.ascontiguousarray(a.transpose(0, 3, 1, 2)))
    feu_arr = np.concatenate(fe_arrs, axis=1)
    feu_arr = (feu_arr - stats["feu_mu"][None, :, None, None]) / stats["feu_sd"][None, :, None, None]
    feu_t = torch.tensor(feu_arr, dtype=torch.float32, device=device)

    clim_t = torch.tensor((stats["CLIM"] - stats["mu_y"]) / stats["sd_y"], dtype=torch.float32, device=device)
    lidx = lag_index(ts, LAGS)
    nb = np.array([[pos.get(k + pd.Timedelta(hours=d), -1) for d in FR] for k in ts], dtype=np.int64)

    return {
        "ts": ts,
        "hours": hours,
        "LIDX_T": torch.tensor(lidx, device=device),
        "H_T": torch.tensor(hours, device=device),
        "NB": nb,
        "I_T": i_t,
        "X_T": x_t,
        "I_ABS": i_abs,
        "WI_T": torch.tensor(wi, dtype=torch.float32, device=device),
        "WX_T": torch.tensor(wx, dtype=torch.float32, device=device),
        "RI_T": torch.tensor(ri, dtype=torch.float32, device=device),
        "RX_T": torch.tensor(rx, dtype=torch.float32, device=device),
        "CLIM_T": clim_t,
        "INS_T": ins_t,
        "FEU_T": feu_t,
        "fe_unet": fe_unet,
    }


def make_batch(b: torch.Tensor, prep: dict[str, object], st_t: dict[str, torch.Tensor]):
    """Construye el batch (x, xg, hh) idéntico a batch_inputs de notebook_final.ipynb."""
    li = prep["LIDX_T"][b]
    bs = len(b)
    g = prep["I_T"][li].permute(0, 1, 4, 2, 3).reshape(bs, 4 * L, 70, 35)
    t_ = li[:, T0]
    gt = prep["I_ABS"][t_]
    oro = torch.stack(
        [
            gt[..., 2] * st_t["GX"][None] + gt[..., 3] * st_t["GY"][None],
            gt[..., 2] * st_t["GY"][None] - gt[..., 3] * st_t["GX"][None],
        ],
        1,
    )
    h = prep["H_T"][b]
    ang = 2 * np.pi * h.float() / 24.0
    hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None].expand(bs, 2, 70, 35)
    clim = prep["CLIM_T"][h].permute(0, 3, 1, 2)
    xg = prep["X_T"][li].permute(0, 1, 4, 2, 3).reshape(bs, 4 * L, 17, 13)

    x = torch.cat(
        [
            g,
            gt.permute(0, 3, 1, 2),
            prep["WI_T"][t_].permute(0, 3, 1, 2),
            prep["RI_T"][t_].permute(0, 3, 1, 2),
            clim,
            hh,
            oro,
            st_t["STATIC"][None].expand(bs, -1, -1, -1),
            prep["INS_T"][t_],
            prep["FEU_T"][t_],
        ],
        1,
    )
    xg = torch.cat([xg, prep["WX_T"][t_].permute(0, 3, 1, 2), prep["RX_T"][t_].permute(0, 3, 1, 2)], 1)
    return x, xg, hh[:, :, 0, 0]
