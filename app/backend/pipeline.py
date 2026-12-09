"""Actualiza la caché del producto con el contrato HTTP v2 del servicio de Steven."""

import argparse
import logging
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

import httpx
import numpy as np
from pydantic import ValidationError

from app.gfs_forecast import LATS, LONS, get_gfs_forecast
from app.modelo_api.schemas import PredictionResponse

from .reglas import evaluar_zona
from .store import Store
from .zonas import ZONAS

LOGGER = logging.getLogger(__name__)
APP_DIR = Path(__file__).resolve().parents[1]
TIME_FORMAT = "%Y%m%d%H"
FRAME_KEYS = ("rh", "temp_c", "u", "v", "wind_speed", "fire_index")
ORIENTATION = "row0_south"
LEADS = tuple(range(0, 73, 3))


def utc_now():
    """Hora actual con zona UTC."""
    return datetime.now(timezone.utc)


def iso_utc(dt):
    """Formatea una fecha UTC como ISO 8601 con sufijo Z."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class Settings:
    """Configuración de la plataforma; se lee de variables de entorno."""

    mode: Literal["live", "demo"] = "demo"
    model_url: str = "http://127.0.0.1:8002"
    db_path: Path = APP_DIR / "cache" / "platform.sqlite3"
    refresh_seconds: int = 10800
    retry_seconds: int = 300
    model_timeout_seconds: int = 300
    cors_origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")

    @classmethod
    def from_env(cls):
        """Construye la configuración desde el entorno y valida sus valores."""
        defaults = cls()
        mode = os.getenv("PLATFORM_MODE", defaults.mode)
        if mode not in ("live", "demo"):
            raise ValueError("PLATFORM_MODE debe ser live o demo.")
        refresh_s = int(os.getenv("REFRESH_SECONDS", str(defaults.refresh_seconds)))
        retry_s = int(os.getenv("RETRY_SECONDS", str(defaults.retry_seconds)))
        timeout_s = int(os.getenv("MODEL_TIMEOUT_SECONDS", str(defaults.model_timeout_seconds)))
        if min(refresh_s, retry_s, timeout_s) <= 0:
            raise ValueError("Los intervalos y el timeout deben ser positivos.")
        origins = os.getenv("CORS_ORIGINS", ",".join(defaults.cors_origins))
        return cls(
            mode=mode,
            model_url=os.getenv("MODEL_API_URL", defaults.model_url),
            db_path=Path(os.getenv("DATABASE_PATH", str(defaults.db_path))),
            refresh_seconds=refresh_s,
            retry_seconds=retry_s,
            model_timeout_seconds=timeout_s,
            cors_origins=tuple(origin.strip() for origin in origins.split(",") if origin.strip()),
        )


class RefreshError(RuntimeError):
    """Fallo al generar una emisión; `code` es el código que expone la API."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def model_json(client, method, path, **kwargs):
    """Llama al servicio del modelo y devuelve su JSON o lanza RefreshError."""
    try:
        response = client.request(method, path, **kwargs)
    except httpx.RequestError as exc:
        raise RefreshError(
            "MODEL_UNAVAILABLE", "No se pudo conectar con el servicio de modelo."
        ) from exc
    if response.is_error:
        if response.status_code == 422:
            raise RefreshError("MODEL_REJECTED_INPUT", "El servicio rechazó la entrada GFS.")
        if response.status_code == 503:
            try:
                detail = response.json().get("detail", {})
                if detail.get("code") == "MODEL_WEIGHTS_MISSING":
                    raise RefreshError(
                        "MODEL_WEIGHTS_MISSING", "El servicio de modelo requiere los artefactos v12."
                    )
            except (ValueError, AttributeError):
                pass
        raise RefreshError(
            "MODEL_UNAVAILABLE", f"El servicio de modelo respondió HTTP {response.status_code}."
        )
    try:
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("Se esperaba un objeto JSON.")
        return payload
    except ValueError as exc:
        raise RefreshError(
            "INVALID_MODEL_RESPONSE", "El servicio devolvió una respuesta JSON inválida."
        ) from exc


def fetch_live_gfs(anchor):
    """Descarga la ventana GFS de 244 h (-168 a +75) alrededor de `anchor`."""
    try:
        grid, times = get_gfs_forecast(past_hours=169, forecast_hours=76)
        window = [(anchor + timedelta(hours=h)).strftime(TIME_FORMAT) for h in range(-168, 76)]
        positions = {str(value): i for i, value in enumerate(times)}
        grid = grid[[positions[hour] for hour in window]]
        if grid.shape != (244, 17, 13, 4) or not np.isfinite(grid).all():
            raise ValueError("Grilla GFS incompleta o no finita.")
        return grid, window
    except Exception as exc:  # pylint: disable=broad-exception-caught
        LOGGER.warning("Falló la descarga o la validación de GFS: %s", exc)
        raise RefreshError(
            "GFS_UNAVAILABLE", "Open-Meteo no entregó toda la ventana horaria GFS."
        ) from exc


def validate_prediction(payload, metadata, expected_issue, mode):
    """Comprueba que la respuesta del modelo cumple el contrato v2 y la devuelve."""
    try:
        prediction = PredictionResponse.model_validate(payload)
        issue = datetime.strptime(
            prediction.issued_at_utc, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
        if expected_issue and prediction.issued_at_utc != expected_issue:
            raise ValueError("La emisión devuelta difiere de la solicitada.")
        if mode == "live" and (prediction.status != "live" or prediction.seeds_used < 1):
            raise ValueError("Se necesitan predicciones del modelo entrenado en modo live.")
        domain = prediction.domain
        if (
            prediction.schema_version != "2"
            or metadata.get("schema_version") != "2"
            or domain.model_dump() != metadata.get("domain")
            or (domain.rows, domain.cols, domain.orientation) != (70, 35, ORIENTATION)
            or len(domain.lats) != domain.rows
            or len(domain.lons) != domain.cols
            or not np.all(np.diff(domain.lats) > 0)
            or not np.all(np.diff(domain.lons) > 0)
            or not np.isfinite([*domain.lats, *domain.lons, *domain.bounds.values()]).all()
            or not set(FRAME_KEYS) <= prediction.units.keys()
            or not metadata.get("fire_index_levels")
        ):
            raise ValueError("Metadatos de la grilla incompatibles.")
        leads = tuple(frame.lead_hours for frame in prediction.frames)
        if prediction.step_hours != 3 or leads != LEADS:
            raise ValueError("Cantidad o cadencia de cuadros incorrecta.")
        for frame in prediction.frames:
            if frame.valid_at_utc != iso_utc(issue + timedelta(hours=frame.lead_hours)):
                raise ValueError("Hora de validez incompatible con la emisión.")
            values = [getattr(frame, name) for name in FRAME_KEYS]
            if any(
                np.shape(matrix) != (70, 35) or not np.isfinite(matrix).all() for matrix in values
            ):
                raise ValueError("Matriz ausente, deformada o no finita.")
            index = np.asarray(frame.fire_index)
            if np.any((index < 0) | (index > 100)):
                raise ValueError("Índice fuera de 0–100.")
        if not prediction.zones:
            raise ValueError("Faltan series por zona.")
        for zone in prediction.zones:
            row, col = zone["row_south_idx"], zone["col_idx"]
            series = zone["series"]
            inside = 0 <= row < domain.rows and 0 <= col < domain.cols
            if not inside or len(series) != len(LEADS):
                raise ValueError("Celda o serie de zona incompatibles.")
            for item, frame in zip(series, prediction.frames):
                if (
                    item["lead_hours"] != frame.lead_hours
                    or item["valid_at_utc"] != frame.valid_at_utc
                    or item["fire_index"] != frame.fire_index[row][col]
                ):
                    raise ValueError("La serie de zona no coincide con sus cuadros.")
    except (ValidationError, TypeError, ValueError, KeyError) as exc:
        LOGGER.warning("Respuesta incompatible del modelo: %s", exc)
        raise RefreshError(
            "INVALID_MODEL_RESPONSE", "El servicio de modelo incumplió el contrato v2."
        ) from exc
    return prediction


def legacy_zone_fields(zones, frames, grid):
    """Completa las claves de heladas usadas por las rutas preexistentes."""
    for zone in zones:
        r, c = zone["row_south_idx"], zone["col_idx"]
        values = np.array([
            [frame.rh[r][c], frame.temp_c[r][c] + 273.15, frame.u[r][c], frame.v[r][c]]
            for frame in frames
        ])
        hours = [f.valid_at_lima for f in frames]
        legacy = evaluar_zona(values[:, None, None, :], hours, 0, 0, str)
        reference = ZONAS.get(zone["id"], zone)
        gfs_tmin = None
        if grid is not None:
            gr = np.abs(LATS - reference["lat"]).argmin()
            gc = np.abs(LONS - reference["lon"]).argmin()
            gfs_tmin = round(float(grid[168:241:3, gr, gc, 1].min()) - 273.15, 1)
        zone["legacy"] = dict(
            legacy,
            lat=reference["lat"],
            lon=reference["lon"],
            altitud=zone["altitud_m"],
            gfs_tmin=gfs_tmin,
        )


def refresh(settings, store):
    """Genera una emisión (live o demo), la valida y la publica en `store`."""
    started = time.monotonic()
    expected_issue = grid = None
    with httpx.Client(
        base_url=settings.model_url,
        timeout=httpx.Timeout(settings.model_timeout_seconds, connect=5),
        trust_env=False,
    ) as client:
        query = {"orientation_out": ORIENTATION}
        if settings.mode == "live":
            health = model_json(client, "GET", "/health")
            if health.get("model_ready") is not True:
                raise RefreshError(
                    "MODEL_WEIGHTS_MISSING", "El servicio de modelo requiere los artefactos v12."
                )
            anchor = utc_now().replace(minute=0, second=0, microsecond=0)
            grid, times = fetch_live_gfs(anchor)
            expected_issue = iso_utc(anchor)
            issued_at_kind, source = "platform_reference", "open_meteo_gfs_global"
            payload = model_json(client, "POST", "/fire-index", json={
                **query,
                "issued_at_utc": expected_issue,
                "target_start_utc": anchor.strftime(TIME_FORMAT),
                "times": times,
                "gfs": grid.tolist(),
                "horizon_hours": 72,
                "step_hours": 3,
                "include_grids": True,
                "allow_demo_fallback": False,
            })
        else:
            issued_at_kind, source = "sample_reference", "synthetic_gfs"
            payload = model_json(
                client, "POST", "/predict-sample", json={**query, "allow_demo_fallback": True}
            )
        metadata = model_json(client, "GET", "/metadata", params=query)

    prediction = validate_prediction(payload, metadata, expected_issue, settings.mode)
    try:
        legacy_zone_fields(prediction.zones, prediction.frames, grid)
        frames = [frame.model_dump() for frame in prediction.frames]
        summary = prediction.model_dump(exclude={"frames", "zones"})
        summary.update(
            status=settings.mode,
            inference_status=prediction.status,
            stored_at_utc=iso_utc(utc_now()),
            source=source,
            issued_at_kind=issued_at_kind,
            fire_index_levels=metadata["fire_index_levels"],
            duration_seconds=round(time.monotonic() - started, 2),
            hours=[
                {key: frame[key] for key in ("lead_hours", "valid_at_utc", "valid_at_lima")}
                for frame in frames
            ],
        )
        if settings.mode == "demo":
            summary["warnings"] = [
                "Emisión de demostración con entrada GFS sintética.", *summary["warnings"]
            ]
        return store.publish(settings.mode, summary, frames, prediction.zones)
    except (IndexError, ValueError, KeyError, TypeError) as exc:
        LOGGER.warning("No se pudo serializar la emisión: %s", exc)
        raise RefreshError(
            "INVALID_MODEL_RESPONSE", "El servicio de modelo entregó resultados incompatibles."
        ) from exc


def main():
    """CLI: genera una emisión y la publica en SQLite."""
    parser = argparse.ArgumentParser(description="Genera una emisión y la publica en SQLite.")
    parser.parse_args()
    settings = Settings.from_env()
    store = Store(settings.db_path)
    store.initialize()
    try:
        emission_id = refresh(settings, store)
    except RefreshError as exc:
        parser.exit(1, f"{exc.code}: {exc}\n")
    print(f"Emisión publicada: {emission_id} ({settings.mode})")


if __name__ == "__main__":
    main()
