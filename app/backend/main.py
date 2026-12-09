"""API pública de Pulso de Ladera. Ejecutar uvicorn app.backend.main:app."""

import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .pipeline import APP_DIR, FRAME_KEYS, RefreshError, Settings, iso_utc, refresh, utc_now
from .store import Store

LOGGER = logging.getLogger(__name__)
VERSION = "/api/v1"
LIMA = timezone(timedelta(hours=-5))
PositiveId = Annotated[int, Path(ge=1)]
Lead = Annotated[int, Path(ge=0)]
GridRow = Annotated[int, Path(ge=0, lt=70)]
GridCol = Annotated[int, Path(ge=0, lt=35)]


def error(code, message, http_status):
    return HTTPException(http_status, detail={"code": code, "message": message})


def cache_age(emission):
    return max(0, int((utc_now() - datetime.fromisoformat(emission["stored_at_utc"])).total_seconds()))


def create_app(settings=None):
    cfg = settings or Settings.from_env()
    store = Store(cfg.db_path)
    refreshing = False
    last_attempt = None
    last_error = None

    def latest():
        return next(iter(store.list(cfg.mode, limit=1)), None)

    def freshness(emission):
        expired = cfg.mode == "live" and datetime.fromisoformat(emission["hours"][-1]["valid_at_utc"]) <= utc_now()
        return "stale" if expired or cache_age(emission) >= cfg.refresh_seconds else "ready"

    async def loop():
        nonlocal refreshing, last_attempt, last_error
        while True:
            try:
                emission = await asyncio.to_thread(latest)
                if emission and freshness(emission) == "ready":
                    await asyncio.sleep(cfg.refresh_seconds - cache_age(emission))
                    continue
                refreshing = True
                last_attempt = iso_utc(utc_now())
                emission_id = await asyncio.to_thread(refresh, cfg, store)
                LOGGER.info("Emisión %s publicada (%s).", emission_id, cfg.mode)
                last_error = None
                delay = cfg.refresh_seconds
            except RefreshError as exc:
                LOGGER.warning("Actualización fallida (%s): %s", exc.code, exc)
                last_error = {"code": exc.code, "message": str(exc)}
                delay = cfg.retry_seconds
            except Exception:
                LOGGER.exception("No se pudo actualizar el pronóstico.")
                last_error = {"code": "REFRESH_FAILED", "message": "Falló la actualización del pronóstico."}
                delay = cfg.retry_seconds
            finally:
                refreshing = False
            await asyncio.sleep(delay)

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        task = asyncio.create_task(loop())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    api = FastAPI(
        title="Pulso de Ladera · API de la plataforma",
        description="Pronóstico en la Cordillera Blanca e índice de condiciones favorables a la propagación de incendios.",
        version="1.0.0",
        lifespan=lifespan,
    )
    api.add_middleware(GZipMiddleware, minimum_size=1024)
    api.add_middleware(CORSMiddleware, allow_origins=list(cfg.cors_origins), allow_methods=["GET"], allow_headers=["*"])

    @api.exception_handler(RequestValidationError)
    async def invalid_parameters(request, exc):
        errors = [{"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()]
        return JSONResponse(status_code=422, content={"detail": {
            "code": "INVALID_PARAMETERS",
            "message": "Revisa los parámetros de la consulta.",
            "fields": errors,
        }})

    @api.exception_handler(sqlite3.Error)
    async def database_error(request, exc):
        LOGGER.error("Error de SQLite: %s", exc)
        return JSONResponse(status_code=503, content={"detail": {
            "code": "DATABASE_UNAVAILABLE", "message": "La base de datos del pronóstico no está disponible."
        }})

    def require_latest():
        emission = latest()
        if emission is None:
            failure = last_error or {"code": "FORECAST_PENDING", "message": "La primera emisión está pendiente."}
            raise HTTPException(503, detail=failure, headers={"Retry-After": str(cfg.retry_seconds)})
        return dict(emission, freshness=freshness(emission), cache_age_seconds=cache_age(emission))

    def require_frame(emission_id, lead_hours):
        result = store.frame(cfg.mode, emission_id, lead_hours)
        if result is None:
            emission_detail(emission_id)
            raise error("FRAME_NOT_FOUND", "La emisión no contiene ese plazo horario.", 404)
        return result

    def require_zones(emission_id):
        zones = store.zones(cfg.mode, emission_id)
        if zones is None:
            raise error("EMISSION_NOT_FOUND", "La emisión solicitada no existe.", 404)
        return zones

    def require_zone(emission_id, zone_id):
        zone = next((entry for entry in require_zones(emission_id) if entry["id"] == zone_id), None)
        if zone is None:
            raise error("ZONE_NOT_FOUND", "La zona solicitada no existe.", 404)
        return zone

    @api.get("/health")
    def health():
        """Comprueba que el backend pueda leer su base local."""
        store.health()
        return {"ok": True, "mode": cfg.mode}

    @api.get(f"{VERSION}/status")
    def status():
        """Estado de disponibilidad y del último intento de actualización."""
        emission = latest()
        return {
            "mode": cfg.mode,
            "availability": freshness(emission) if emission else ("unavailable" if last_error else "pending"),
            "refresh_in_progress": refreshing,
            "last_attempt_at_utc": last_attempt,
            "last_error": last_error,
            "latest_emission_id": emission["id"] if emission else None,
            "last_success_at_utc": emission["stored_at_utc"] if emission else None,
            "cache_age_seconds": cache_age(emission) if emission else None,
            "refresh_interval_seconds": cfg.refresh_seconds,
        }

    @api.get(f"{VERSION}/emissions")
    def emissions(limit: Annotated[int, Query(ge=1, le=100)] = 20, offset: Annotated[int, Query(ge=0)] = 0):
        """Historial por emisión en UTC, de más reciente a más antigua."""
        return {"items": store.list(cfg.mode, limit, offset), "limit": limit, "offset": offset}

    @api.get(f"{VERSION}/emissions/latest")
    def latest_emission():
        """Última emisión publicada, con dominio, unidades, niveles y plazos."""
        return require_latest()

    @api.get(f"{VERSION}/emissions/{{emission_id}}")
    def emission_detail(emission_id: PositiveId):
        emission = store.emission(cfg.mode, emission_id)
        if emission is None:
            raise error("EMISSION_NOT_FOUND", "La emisión solicitada no existe.", 404)
        return emission

    @api.get(f"{VERSION}/emissions/{{emission_id}}/frames/{{lead_hours}}")
    def frame_detail(emission_id: PositiveId, lead_hours: Lead):
        """Matrices WRF de 70 × 35 para un plazo horario."""
        frame, _ = require_frame(emission_id, lead_hours)
        return frame

    @api.get(f"{VERSION}/emissions/{{emission_id}}/frames/{{lead_hours}}/cells/{{row}}/{{col}}")
    def cell_detail(emission_id: PositiveId, lead_hours: Lead, row: GridRow, col: GridCol):
        """Variables e ICP de una celda en el plazo pedido."""
        frame, emission = require_frame(emission_id, lead_hours)
        return {
            "emission_id": emission_id,
            "status": emission["status"],
            "lead_hours": lead_hours,
            "valid_at_utc": frame["valid_at_utc"],
            "valid_at_lima": frame["valid_at_lima"],
            "row": row,
            "col": col,
            "lat": emission["domain"]["lats"][row],
            "lon": emission["domain"]["lons"][col],
            **{key: frame[key][row][col] for key in FRAME_KEYS},
        }

    @api.get(f"{VERSION}/emissions/{{emission_id}}/zones")
    def zones_list(emission_id: PositiveId):
        """Resúmenes por zona priorizada, ordenados por máximo ICP."""
        return [
            {key: value for key, value in zone.items() if key not in {"series", "legacy"}}
            for zone in require_zones(emission_id)
        ]

    @api.get(f"{VERSION}/emissions/{{emission_id}}/zones/{{zone_id}}")
    def zone_detail(emission_id: PositiveId, zone_id: str):
        """Serie temporal y máximo ICP de una zona priorizada."""
        zone = require_zone(emission_id, zone_id)
        return {key: value for key, value in zone.items() if key != "legacy"}

    @api.get("/api/estado", deprecated=True)
    def estado():
        emission = require_latest()
        return {
            "generado": datetime.fromisoformat(emission["stored_at_utc"]).astimezone(LIMA).strftime("%Y-%m-%d %H:00"),
            "desde": emission["hours"][0]["valid_at_lima"],
            "hasta": emission["hours"][-1]["valid_at_lima"],
            "segundos": emission["duration_seconds"],
            "modelo": emission["model_version"],
            "static": emission["static_source"],
            "status": emission["status"],
            "freshness": emission["freshness"],
        }

    @api.get("/api/zonas", deprecated=True)
    def zonas():
        emission = require_latest()
        return [
            {
                "id": zone["id"],
                "nombre": zone["nombre"],
                "status": emission["status"],
                **{key: zone["legacy"][key] for key in ("lat", "lon", "altitud", "tmin", "gfs_tmin", "viento_max", "alertas")},
            }
            for zone in require_zones(emission["id"])
        ]

    @api.get("/api/zona/{zid}", deprecated=True)
    def zona(zid: str):
        emission = require_latest()
        zone = require_zone(emission["id"], zid)
        return dict(zone["legacy"], id=zid, nombre=zone["nombre"], status=emission["status"])

    dist = APP_DIR / "frontend" / "dist"
    if dist.exists():
        api.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
    else:
        @api.get("/", include_in_schema=False)
        def docs():
            return RedirectResponse("/docs")

    return api


app = create_app()
