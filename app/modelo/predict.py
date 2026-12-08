"""Motor de inferencia del modelo v12 (GFS 27 km -> WRF 3 km) para el producto y API."""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from .features import (
    CG,
    FE_DIM,
    FR,
    KC,
    L,
    NF,
    NR,
    UNet,
    build_static_tensors,
    make_batch,
    prepare_inference_tensors,
)
from .postprocess import FIX_AUX, apply_00utc_ridge, apply_bands, smooth_wind

APP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = APP_DIR.parent


class ModelNotReadyError(RuntimeError):
    """Se lanza cuando faltan pesos reales (.pt) o stats_full.npz y no se permite fallback."""


@dataclass
class InferenceResult:
    """Salida estructurada de una corrida de inferencia."""

    fields: np.ndarray  # (N, 70, 35, 4) float32 [RH %, T K, U m/s, V m/s], fila 0 = sur
    times: np.ndarray  # (N,) str YYYYMMDDHH en UTC
    lead_hours: np.ndarray  # (N,) int horas respecto a target_start
    status: str  # "live" | "demo"
    model_version: str
    seeds_used: int
    static_source: str
    warnings: list[str]
    static: dict[str, np.ndarray]


def _load_static_fallback() -> tuple[dict[str, np.ndarray], str]:
    """Carga static.npz oficial o la grilla provisional de app/backend/static_data.py."""
    for p in (APP_DIR / "static.npz", REPO_ROOT / "data" / "static.npz"):
        if p.exists():
            d = dict(np.load(p))
            return d, "kaggle"
    try:
        from backend.static_data import cargar_static  # type: ignore

        d = cargar_static()
        src = str(d.get("_origen", "provisional"))
        return d, src
    except Exception:
        lats = np.linspace(-10.26, -8.40, 70, dtype=np.float32)
        lons = np.linspace(-78.03, -77.10, 35, dtype=np.float32)
        glat = np.round(np.arange(-7.25, -11.25 - 1e-9, -0.25), 2).astype(np.float32)
        glon = np.round(np.arange(-79.0, -76.0 + 1e-9, 0.25), 2).astype(np.float32)
        return {
            "dem": np.full((70, 35), 3200.0, dtype=np.float32),
            "wrf_lats": lats,
            "wrf_lons": lons,
            "gfs_lats": glat,
            "gfs_lons": glon,
        }, "provisional_plano"


class DownscalingEngine:
    """Carga pesos v12 + stats_full.npz y ejecuta inferencia reproducible en CPU/GPU."""

    def __init__(self, models_dir: str | Path | None = None, device: str | None = None) -> None:
        self.models_dir = Path(models_dir) if models_dir else (REPO_ROOT / "models")
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.stats: dict[str, np.ndarray] | None = None
        self.static: dict[str, np.ndarray] = {}
        self.static_source: str = "unknown"
        self.static_tensors: dict[str, torch.Tensor] | None = None
        self.models: list[UNet] = []
        self.ckpt_paths: list[Path] = []
        self.ready: bool = False
        self.load_error: str | None = None

    def load(self) -> None:
        """Carga stats_full.npz y los checkpoints unet_FULL_lineal_s*.pt disponibles."""
        stats_path = self.models_dir / "stats_full.npz"
        ckpt_candidates = sorted(
            Path(p)
            for p in (
                glob.glob(str(self.models_dir / "unet_FULL_lineal_s*.pt"))
                + glob.glob(str(self.models_dir / "**" / "unet_FULL_lineal_s*.pt"), recursive=True)
                + glob.glob(str(self.models_dir / "modelo.pt"))
            )
        )
        # Evita duplicados preservando orden
        seen = set()
        self.ckpt_paths = []
        for p in ckpt_candidates:
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                self.ckpt_paths.append(p)

        if not stats_path.exists() or not self.ckpt_paths:
            self.static, self.static_source = _load_static_fallback()
            missing = []
            if not stats_path.exists():
                missing.append(str(stats_path))
            if not self.ckpt_paths:
                missing.append("unet_FULL_lineal_s*.pt en models/")
            self.load_error = f"Faltan artefactos de producción: {', '.join(missing)}"
            self.ready = False
            self.models = []
            return

        self.stats = dict(np.load(stats_path, allow_pickle=False))
        self.static = {
            k: self.stats[k]
            for k in ("dem", "wrf_lats", "wrf_lons", "gfs_lats", "gfs_lons")
            if k in self.stats
        }
        self.static_source = "kaggle"
        self.static_tensors = build_static_tensors(self.stats, self.device)

        fe_unet = [str(k) for k in self.stats["fe_unet"].tolist()]
        n_fe = sum(FE_DIM[k] for k in fe_unet)
        c_base = 4 * L + 4 + 3 + NR + 4 + 2 + 2 + int(self.static_tensors["STATIC"].shape[0])
        cin = c_base + 2 + n_fe  # insol (2) + fe_unet

        loaded: list[UNet] = []
        for p in self.ckpt_paths:
            sd = torch.load(p, map_location=self.device, weights_only=True)
            expected_c = sd["e1.c1.weight"].shape[1]
            actual_c = cin + 8 + 16  # n_static=8, NC=16
            if expected_c != actual_c:
                raise ValueError(
                    f"Incompatibilidad de canales en {p.name}: checkpoint espera {expected_c}, "
                    f"features construye {actual_c} (fe_unet={fe_unet})"
                )
            m = UNet(cin=cin, w=64, coarse=True, cg=CG, opt={"coarse": True, "insol": True, "fe": True, "lin": True}, sgrid=self.static_tensors["SGRID"]).to(self.device)
            m.load_state_dict(sd, strict=True)
            m.eval()
            loaded.append(m)

        self.models = loaded
        self.ready = True
        self.load_error = None

    @torch.no_grad()
    def predict_horizon(
        self,
        X: np.ndarray,
        times: np.ndarray,
        target_start_utc: str | None = None,
        horizon_hours: int = 72,
        step_hours: int = 3,
        allow_demo_fallback: bool = False,
        batch_size: int = 32,
    ) -> InferenceResult:
        """Ejecuta el downscaling sobre la secuencia GFS y extrae los cuadros +0..+horizon_hours cada step_hours."""
        X_arr = np.asarray(X, dtype=np.float32)
        t_arr = np.asarray(times).astype(str)
        ts = pd.to_datetime(t_arr, format="%Y%m%d%H")
        warnings: list[str] = []

        if target_start_utc:
            t_start = pd.to_datetime(target_start_utc, format="%Y%m%d%H")
        else:
            # Por defecto: alinea el final a ts[-1] para asegurar los 25 cuadros (+0..+horizon_hours)
            cand_end = ts[-1]
            t_start = max(ts[0], cand_end - pd.Timedelta(hours=horizon_hours))
            rem = t_start.hour % step_hours
            if rem != 0 and (t_start - pd.Timedelta(hours=rem)) >= ts[0]:
                t_start = t_start - pd.Timedelta(hours=rem)
            elif rem != 0:
                t_start = t_start + pd.Timedelta(hours=(step_hours - rem))

        target_times = [t_start + pd.Timedelta(hours=h) for h in range(0, horizon_hours + 1, step_hours)]
        pos = {k: i for i, k in enumerate(ts)}
        ids = []
        lead_hours = []
        for h_lead, kt in zip(range(0, horizon_hours + 1, step_hours), target_times):
            if kt in pos:
                ids.append(pos[kt])
                lead_hours.append(h_lead)

        if not ids:
            raise ValueError("No hay intersección entre las horas solicitadas y `times` proporcionados.")

        ids_np = np.asarray(ids, dtype=np.int64)
        hist_hours = (t_start - ts[0]).total_seconds() / 3600.0
        if hist_hours < 168:
            warnings.append(
                f"Contexto pasado de {hist_hours:.0f} h (< 168 h recomendadas para ROLL_H=[24,72,168]); "
                "se usó relleno de borde."
            )
        if len(ids_np) < (horizon_hours // step_hours + 1):
            warnings.append(f"Solo se encontraron {len(ids_np)} de {horizon_hours // step_hours + 1} cuadros solicitados.")

        if not self.ready:
            if not allow_demo_fallback:
                raise ModelNotReadyError(self.load_error or "Pesos del modelo no cargados.")
            from ejemplo_producto import predecir as _relleno
            from gfs_forecast import make_windows

            warnings.append("MODO DEMO (placeholder): usando interpolación + gradiente térmico; no es el modelo v12.")
            xw, _ = make_windows(X_arr, t_arr)
            pred = _relleno(xw[ids_np], self.static)
            pred[..., 0] = np.clip(pred[..., 0], 0.0, 100.0)
            return InferenceResult(
                fields=pred.astype(np.float32),
                times=t_arr[ids_np],
                lead_hours=np.asarray(lead_hours, dtype=np.int32),
                status="demo",
                model_version="placeholder_relleno",
                seeds_used=0,
                static_source=self.static_source,
                warnings=warnings,
                static=self.static,
            )

        assert self.stats is not None and self.static_tensors is not None
        prep = prepare_inference_tensors(X_arr, t_arr, self.stats, self.static_tensors, self.device)
        nb = prep["NB"]
        hours_all = prep["hours"]
        asd = self.stats["ASD"]
        clim = self.stats["CLIM"]

        need = [ids_np] + [nb[ids_np, k][nb[ids_np, k] >= 0] for k in range(NF) if FR[k] != 0]
        uniq_s = np.unique(np.concatenate(need))

        cen_sum = np.zeros((len(ids_np), 70, 35, 4), dtype=np.float32)
        nbr_sum = np.zeros((len(ids_np), 70, 35, 4), dtype=np.float32)
        base = clim[hours_all[ids_np]]

        for mdl in self.models:
            out_s = np.empty((len(uniq_s), 70, 35, NF, 4), dtype=np.float32)
            for s in range(0, len(uniq_s), batch_size):
                b = torch.tensor(uniq_s[s : s + batch_size], device=self.device)
                x_b, xg_b, hh_b = make_batch(b, prep, self.static_tensors)
                out_s[s : s + len(b)] = mdl(x_b, xg_b, hh_b).float().cpu().numpy()

            cen = base + out_s[np.searchsorted(uniq_s, ids_np), ..., KC, :] * asd
            acc = np.zeros_like(cen)
            cnt = np.zeros(len(ids_np), dtype=np.float32)
            for k, d in enumerate(FR):
                if d == 0:
                    continue
                src = nb[ids_np, FR.index(-d)]
                ok = src >= 0
                if ok.any():
                    acc[ok] += out_s[np.searchsorted(uniq_s, src[ok]), ..., k, :]
                    cnt[ok] += 1.0
            c4 = cnt[:, None, None, None]
            nbr = np.where(c4 > 0, base + acc / np.maximum(c4, 1.0) * asd, cen)
            cen_sum += cen
            nbr_sum += nbr

        n_seeds = len(self.models)
        cen_mean = cen_sum / n_seeds
        nbr_mean = nbr_sum / n_seeds
        p_raw = (1.0 - FIX_AUX) * cen_mean + FIX_AUX * nbr_mean

        hrs_target = hours_all[ids_np]
        p_band = apply_bands(p_raw, hrs_target, self.stats)
        p_00 = apply_00utc_ridge(p_band, X_arr[ids_np], hrs_target, self.stats)
        p_final = smooth_wind(p_00, hrs_target)
        p_final[..., 0] = np.clip(p_final[..., 0], 0.0, 100.0)

        return InferenceResult(
            fields=p_final.astype(np.float32),
            times=t_arr[ids_np],
            lead_hours=np.asarray(lead_hours, dtype=np.int32),
            status="live",
            model_version=f"v12_lineal_{n_seeds}seeds",
            seeds_used=n_seeds,
            static_source=self.static_source,
            warnings=warnings,
            static=self.static,
        )


# ---------------------------------------------------------------------------
# Interfaz compatible con app/backend/pipeline.py (cargar / predecir)
# ---------------------------------------------------------------------------
_DEFAULT_ENGINE: DownscalingEngine | None = None


def cargar(models_dir: str | Path | None = None) -> DownscalingEngine:
    """Carga el motor global de inferencia; lanza ModelNotReadyError si faltan pesos reales."""
    global _DEFAULT_ENGINE
    eng = DownscalingEngine(models_dir=models_dir)
    eng.load()
    if not eng.ready:
        raise ModelNotReadyError(eng.load_error or "Faltan pesos reales en models/.")
    _DEFAULT_ENGINE = eng
    return eng


def predecir(X: np.ndarray, times: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Contrato directo para backend/pipeline.py: devuelve (Y (25,70,35,4), tY (25,))."""
    global _DEFAULT_ENGINE
    if _DEFAULT_ENGINE is None:
        _DEFAULT_ENGINE = cargar()
    res = _DEFAULT_ENGINE.predict_horizon(X, times, horizon_hours=72, step_hours=3, allow_demo_fallback=False)
    return res.fields, res.times
