"""Esquemas Pydantic y validaciones estrictas del contrato FastAPI (schema_version: 2)."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

import numpy as np
from pydantic import BaseModel, Field, model_validator


class DownscaleRequest(BaseModel):
    """Entrada GFS para superresolución (17x13x4) y cálculo de índice."""

    issued_at_utc: str | None = Field(
        default=None,
        description="Marca de emisión del GFS en ISO-8601 UTC (ej. '2026-12-08T00:00:00Z').",
    )
    times: list[str] = Field(
        ...,
        min_length=28,
        description="Lista ordenada de H timestamps en formato 'YYYYMMDDHH' UTC (ideal >= 168 h pasadas + 75 h futuras).",
    )
    gfs: list[list[list[list[float]]]] = Field(
        ...,
        description="Tensor (H, 17, 13, 4) con [RH (%), T (K), U (m/s), V (m/s)], fila 0 = norte, col 0 = oeste.",
    )
    target_start_utc: str | None = Field(
        default=None,
        description="Timestamp inicial 'YYYYMMDDHH' UTC para los 25 cuadros (+0..+72 h). Opcional.",
    )
    horizon_hours: int = Field(default=72, ge=0, le=168)
    step_hours: int = Field(default=3, ge=1, le=24)
    orientation_out: Literal["row0_south", "row0_north"] = Field(
        default="row0_south",
        description="Orientación espacial de las matrices 70x35 devueltas ('row0_south' es la oficial de Kaggle/static.npz).",
    )
    include_grids: bool = Field(
        default=True,
        description="Si es false, omite las matrices 70x35 por cuadro y devuelve solo resúmenes por zona.",
    )
    allow_demo_fallback: bool = Field(
        default=False,
        description="Si es true y faltan los pesos reales .pt, responde en modo 'demo' explícito; si es false, devuelve HTTP 503.",
    )

    @model_validator(mode="after")
    def validate_gfs_payload(self) -> "DownscaleRequest":
        if len(self.times) != len(self.gfs):
            raise ValueError(f"`times` ({len(self.times)}) y `gfs` ({len(self.gfs)}) deben tener la misma longitud H.")

        parsed = []
        for t in self.times:
            try:
                parsed.append(datetime.strptime(t, "%Y%m%d%H"))
            except ValueError as exc:
                raise ValueError(f"Timestamp inválido '{t}'; se esperaba formato 'YYYYMMDDHH' UTC.") from exc
        if any(parsed[i] >= parsed[i + 1] for i in range(len(parsed) - 1)):
            raise ValueError("`times` debe estar estrictamente ordenado de forma cronológica sin duplicados.")

        arr = np.asarray(self.gfs, dtype=np.float32)
        if arr.ndim != 4 or arr.shape[1:] != (17, 13, 4):
            raise ValueError(f"`gfs` debe tener forma (H, 17, 13, 4); se recibió {arr.shape}.")
        if not np.isfinite(arr).all():
            raise ValueError("`gfs` contiene valores NaN o infinitos.")

        t_min, t_max = float(arr[..., 1].min()), float(arr[..., 1].max())
        if t_min < 180.0 or t_max > 340.0:
            raise ValueError(
                f"Temperatura fuera de rango en Kelvin ([{t_min:.1f}, {t_max:.1f}]). "
                "El canal 1 de `gfs` debe enviarse en Kelvin (ej. °C + 273.15)."
            )
        rh_min, rh_max = float(arr[..., 0].min()), float(arr[..., 0].max())
        if rh_min < -5.0 or rh_max > 105.0:
            raise ValueError(f"Humedad relativa fuera de rango esperado % ([{rh_min:.1f}, {rh_max:.1f}]).")

        if self.target_start_utc is not None:
            try:
                datetime.strptime(self.target_start_utc, "%Y%m%d%H")
            except ValueError as exc:
                raise ValueError("`target_start_utc` debe tener formato 'YYYYMMDDHH' UTC.") from exc
        return self


class SampleRequest(BaseModel):
    """Opciones para ejecutar /predict-sample sin payload externo."""

    orientation_out: Literal["row0_south", "row0_north"] = "row0_south"
    allow_demo_fallback: bool = True
    horizon_hours: int = Field(default=72, ge=3, le=72)
    step_hours: int = Field(default=3, ge=1, le=24)


class DomainInfo(BaseModel):
    rows: int = 70
    cols: int = 35
    resolution_km: float = 3.0
    orientation: Literal["row0_south", "row0_north"]
    lats: list[float]
    lons: list[float]
    bounds: dict[str, float]


class FramePayload(BaseModel):
    lead_hours: int
    valid_at_utc: str
    valid_at_lima: str
    rh: list[list[float]] | None = None
    temp_c: list[list[float]] | None = None
    u: list[list[float]] | None = None
    v: list[list[float]] | None = None
    wind_speed: list[list[float]] | None = None
    fire_index: list[list[int]] | None = None


class PredictionResponse(BaseModel):
    schema_version: str = "2"
    status: Literal["live", "demo"]
    model_version: str
    seeds_used: int
    static_source: str
    issued_at_utc: str
    step_hours: int
    domain: DomainInfo
    units: dict[str, str]
    warnings: list[str]
    frames: list[FramePayload]
    zones: list[dict] | None = None
