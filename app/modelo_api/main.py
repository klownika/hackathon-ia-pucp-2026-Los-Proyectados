"""Servicio FastAPI de Steven: superresolución GFS->WRF e índice de condiciones de incendio.

Ejecutar desde la raíz del repositorio:
    uvicorn app.modelo_api.main:app --host 0.0.0.0 --port 8001 --reload
Swagger UI:
    http://localhost:8001/docs
"""
from __future__ import annotations

import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

APP_DIR = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from modelo.fire_index import (  # noqa: E402
    DEFAULT_ZONES,
    LEVEL_THRESHOLDS,
    compute_fire_conditions,
    summarize_zones,
    to_iso_utc,
    to_lima_str,
)
from modelo.predict import DownscalingEngine, ModelNotReadyError  # noqa: E402
from modelo_api.schemas import (  # noqa: E402
    DomainInfo,
    DownscaleRequest,
    FramePayload,
    PredictionResponse,
    SampleRequest,
)

ENGINE = DownscalingEngine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ENGINE.load()
    yield


app = FastAPI(
    title="Pulso de Ladera · API de Modelo e Índice de Condiciones",
    description=(
        "Servicio de superresolución GFS (17×13, ~27 km) -> WRF (70×35, 3 km) "
        "y cálculo del Índice de Condiciones Favorables a la Propagación de Incendios (0–100)."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


def _orient_grid(arr_2d: np.ndarray, orientation_out: str) -> np.ndarray:
    """Voltea eje de filas si el cliente solicitó row0_north (el modelo opera en row0_south)."""
    return np.flipud(arr_2d) if orientation_out == "row0_north" else arr_2d


def _build_domain(static: dict[str, np.ndarray], orientation_out: str) -> DomainInfo:
    wlat = static["wrf_lats"].astype(float)
    wlon = static["wrf_lons"].astype(float)
    lats_out = wlat[::-1].tolist() if orientation_out == "row0_north" else wlat.tolist()
    return DomainInfo(
        rows=70,
        cols=35,
        resolution_km=3.0,
        orientation=orientation_out,  # type: ignore[arg-type]
        lats=[round(float(x), 5) for x in lats_out],
        lons=[round(float(x), 5) for x in wlon.tolist()],
        bounds={
            "lat_min": round(float(wlat.min()), 5),
            "lat_max": round(float(wlat.max()), 5),
            "lon_min": round(float(wlon.min()), 5),
            "lon_max": round(float(wlon.max()), 5),
        },
    )


def _synthetic_gfs_sample(hours: int = 244, start_utc: str = "2026120100") -> tuple[np.ndarray, list[str]]:
    """Genera una muestra GFS sintética físicamente coherente para pruebas sin internet/Kaggle."""
    t0 = datetime.strptime(start_utc, "%Y%m%d%H")
    times = [(t0 + timedelta(hours=h)).strftime("%Y%m%d%H") for h in range(hours)]
    hr = np.array([(t0 + timedelta(hours=h)).hour for h in range(hours)], dtype=np.float32)

    # Ciclo diurno andino típico (hora local = UTC-5; tarde seca ~18-21 UTC)
    diurnal = np.sin(2.0 * np.pi * (hr - 12.0) / 24.0)[:, None, None]
    lat_grad = np.linspace(0.0, -1.5, 17, dtype=np.float32)[None, :, None]
    lon_grad = np.linspace(4.0, -3.5, 13, dtype=np.float32)[None, None, :]

    temp_k = 285.5 + 4.5 * diurnal + lon_grad + 0.4 * lat_grad
    rh = np.clip(64.0 - 24.0 * diurnal - 2.0 * lon_grad, 15.0, 98.0)
    u = -1.2 - 1.8 * np.maximum(diurnal, 0.0) + 0.1 * lat_grad + 0.0 * lon_grad
    v = 0.8 + 1.1 * diurnal + 0.0 * lat_grad + 0.0 * lon_grad

    gfs = np.stack(
        [
            np.broadcast_to(rh, (hours, 17, 13)),
            np.broadcast_to(temp_k, (hours, 17, 13)),
            np.broadcast_to(u, (hours, 17, 13)),
            np.broadcast_to(v, (hours, 17, 13)),
        ],
        axis=-1,
    ).astype(np.float32)
    return gfs, times


def _run_pipeline(req: DownscaleRequest, include_fire: bool) -> PredictionResponse:
    if not ENGINE.static:
        ENGINE.load()

    X = np.asarray(req.gfs, dtype=np.float32)
    times_arr = np.asarray(req.times, dtype=str)

    try:
        res = ENGINE.predict_horizon(
            X=X,
            times=times_arr,
            target_start_utc=req.target_start_utc,
            horizon_hours=req.horizon_hours,
            step_hours=req.step_hours,
            allow_demo_fallback=req.allow_demo_fallback,
        )
    except ModelNotReadyError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "MODEL_WEIGHTS_MISSING",
                "message": str(exc),
                "hint": "Exporta stats_full.npz y los checkpoints unet_FULL_lineal_s*.pt a models/, o usa allow_demo_fallback=true solo para pruebas.",
            },
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"code": "INVALID_INPUT", "message": str(exc)}) from exc

    fire_out = compute_fire_conditions(res.fields, res.static["dem"]) if include_fire else None
    ws = fire_out["wind_speed"] if fire_out is not None else np.hypot(res.fields[..., 2], res.fields[..., 3])

    frames: list[FramePayload] = []
    for idx in range(len(res.times)):
        t_utc = str(res.times[idx])
        if req.include_grids:
            rh_g = np.round(_orient_grid(res.fields[idx, ..., 0], req.orientation_out), 1).tolist()
            tc_g = np.round(_orient_grid(res.fields[idx, ..., 1] - 273.15, req.orientation_out), 2).tolist()
            u_g = np.round(_orient_grid(res.fields[idx, ..., 2], req.orientation_out), 2).tolist()
            v_g = np.round(_orient_grid(res.fields[idx, ..., 3], req.orientation_out), 2).tolist()
            ws_g = np.round(_orient_grid(ws[idx], req.orientation_out), 2).tolist()
            fi_g = _orient_grid(fire_out["index"][idx], req.orientation_out).tolist() if fire_out is not None else None
        else:
            rh_g = tc_g = u_g = v_g = ws_g = fi_g = None

        frames.append(
            FramePayload(
                lead_hours=int(res.lead_hours[idx]),
                valid_at_utc=to_iso_utc(t_utc),
                valid_at_lima=to_lima_str(t_utc),
                rh=rh_g,
                temp_c=tc_g,
                u=u_g,
                v=v_g,
                wind_speed=ws_g,
                fire_index=fi_g,
            )
        )

    zones = (
        summarize_zones(res.fields, res.times, res.lead_hours, fire_out, res.static, DEFAULT_ZONES)
        if fire_out is not None
        else None
    )

    issued = req.issued_at_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return PredictionResponse(
        status=res.status,  # type: ignore[arg-type]
        model_version=res.model_version,
        seeds_used=res.seeds_used,
        static_source=res.static_source,
        issued_at_utc=issued,
        step_hours=req.step_hours,
        domain=_build_domain(res.static, req.orientation_out),
        units={
            "rh": "%",
            "temp_c": "°C",
            "u": "m/s",
            "v": "m/s",
            "wind_speed": "m/s",
            "fire_index": "0-100 (índice de condiciones, no probabilidad)",
        },
        warnings=res.warnings,
        frames=frames,
        zones=zones,
    )


@app.get("/health")
def health() -> dict:
    """Estado del modelo, semillas cargadas y origen del relieve estático."""
    if not ENGINE.static:
        ENGINE.load()
    return {
        "ok": True,
        "model_ready": ENGINE.ready,
        "status_mode": "live" if ENGINE.ready else "unconfigured",
        "seeds_loaded": len(ENGINE.models),
        "device": ENGINE.device,
        "static_source": ENGINE.static_source,
        "load_error": ENGINE.load_error,
    }


@app.get("/metadata")
def metadata(orientation_out: str = "row0_south") -> dict:
    """Devuelve geometría de la grilla 70x35, niveles del índice y zonas de referencia."""
    if orientation_out not in ("row0_south", "row0_north"):
        raise HTTPException(status_code=422, detail="orientation_out debe ser 'row0_south' o 'row0_north'.")
    if not ENGINE.static:
        ENGINE.load()
    dem_out = _orient_grid(ENGINE.static["dem"], orientation_out)
    return {
        "schema_version": "2",
        "model_ready": ENGINE.ready,
        "gfs_input": {
            "shape": ["H", 17, 13, 4],
            "orientation": "row0_north_col0_west",
            "vars_order": ["RH (%)", "T (K)", "U (m/s)", "V (m/s)"],
            "recommended_past_hours": 168,
            "recommended_future_hours": 75,
        },
        "domain": _build_domain(ENGINE.static, orientation_out).model_dump(),
        "dem_m": np.round(dem_out, 1).tolist(),
        "fire_index_levels": LEVEL_THRESHOLDS,
        "zones": DEFAULT_ZONES,
    }


@app.post("/downscale", response_model=PredictionResponse)
def downscale(req: DownscaleRequest) -> PredictionResponse:
    """Ejecuta el downscaling GFS (27 km) -> WRF (3 km) y devuelve los 25 cuadros (+0..+72 h)."""
    return _run_pipeline(req, include_fire=False)


@app.post("/fire-index", response_model=PredictionResponse)
def fire_index(req: DownscaleRequest) -> PredictionResponse:
    """Ejecuta downscaling + Índice de Condiciones Favorables a la Propagación (0–100)."""
    return _run_pipeline(req, include_fire=True)


@app.post("/predict-sample", response_model=PredictionResponse)
def predict_sample(opts: SampleRequest | None = None) -> PredictionResponse:
    """Prueba end-to-end con una muestra GFS sintética de 244 h (168 h pasadas + 76 h futuras)."""
    cfg = opts or SampleRequest()
    t0 = time.time()
    gfs, times = _synthetic_gfs_sample(hours=244, start_utc="2026120100")
    req = DownscaleRequest(
        issued_at_utc="2026-12-08T00:00:00Z",
        times=times,
        gfs=gfs.tolist(),
        target_start_utc=times[168],
        horizon_hours=cfg.horizon_hours,
        step_hours=cfg.step_hours,
        orientation_out=cfg.orientation_out,
        allow_demo_fallback=cfg.allow_demo_fallback,
    )
    resp = _run_pipeline(req, include_fire=True)
    resp.warnings.append(f"Muestra sintética ejecutada en {time.time() - t0:.2f} s.")
    return resp
