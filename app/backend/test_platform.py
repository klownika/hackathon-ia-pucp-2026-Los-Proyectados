"""Regresiones de publicación, caché y contrato web del backend."""

import copy
import sqlite3
import time
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.backend import main, pipeline
from app.backend.pipeline import LEADS, Settings, iso_utc
from app.backend.store import Store


@pytest.fixture
def bundle(monkeypatch):
    issue = datetime(2026, 12, 8, tzinfo=timezone.utc)
    monkeypatch.setattr(pipeline, "utc_now", lambda: issue)
    matrix = [[42] * 35 for _ in range(70)]
    frames = [
        {
            "lead_hours": h,
            "valid_at_utc": iso_utc(issue + timedelta(hours=h)),
            "valid_at_lima": (issue + timedelta(hours=h - 5)).strftime("%Y-%m-%d %H:00"),
            **{name: matrix for name in pipeline.FRAME_KEYS},
        }
        for h in LEADS
    ]
    domain = {
        "rows": 70, "cols": 35, "resolution_km": 3.0, "orientation": "row0_south",
        "lats": np.linspace(-10.26, -8.4, 70).tolist(), "lons": np.linspace(-78.03, -77.1, 35).tolist(),
        "bounds": {"lat_min": -10.26, "lat_max": -8.4, "lon_min": -78.03, "lon_max": -77.1},
    }
    payload = {
        "schema_version": "2", "status": "live", "model_version": "v12", "seeds_used": 1,
        "static_source": "kaggle", "issued_at_utc": iso_utc(issue), "step_hours": 3,
        "domain": domain, "units": {key: "test" for key in pipeline.FRAME_KEYS},
        "warnings": [], "frames": frames,
        "zones": [{
            "id": "huaraz", "nombre": "Huaraz", "lat": -9.52, "lon": -77.53,
            "altitud_m": 3000, "row_south_idx": 12, "col_idx": 10, "peak_fire_index": 42,
            "series": [
                {key: frame[key] for key in ("lead_hours", "valid_at_utc", "valid_at_lima")} | {"fire_index": 42}
                for frame in frames
            ],
        }],
    }
    metadata = {
        "schema_version": "2", "domain": domain,
        "fire_index_levels": [{"level": "Baja", "min": 0, "max": 44}],
    }
    return issue, payload, metadata


@pytest.fixture
def storage(tmp_path):
    cfg = Settings(db_path=tmp_path / "forecast.sqlite3")
    store = Store(cfg.db_path)
    store.initialize()
    return cfg, store


def test_demo_and_restart_do_not_relabel_or_fetch_again(bundle, storage, monkeypatch):
    issue, prediction, metadata = bundle
    cfg, store = storage
    calls = []

    def model(_client, method, path, **kwargs):
        calls.append((method, path))
        return prediction if path == "/predict-sample" else metadata

    monkeypatch.setattr(pipeline, "model_json", model)
    monkeypatch.setattr(main, "utc_now", lambda: issue)
    emission_id = pipeline.refresh(cfg, store)
    for _ in range(2):
        with TestClient(main.create_app(cfg)) as client:
            base = f"/api/v1/emissions/{emission_id}"
            latest = client.get("/api/v1/emissions/latest").json()
            assert latest["id"] == emission_id
            assert latest["status"] == "demo"
            assert latest["source"] == "synthetic_gfs"
            assert latest["freshness"] == "ready"
            assert latest["inference_status"] == "live"
            assert len(latest["hours"]) == 25
            assert client.get("/api/v1/emissions?limit=1").json()["items"][0]["id"] == emission_id
            assert client.get("/api/v1/emissions?offset=1").json()["items"] == []
            frame = client.get(f"{base}/frames/72")
            assert frame.headers["content-encoding"] == "gzip"
            assert len(frame.json()["fire_index"]) == 70
            cell = client.get(f"{base}/frames/72/cells/12/10").json()
            assert cell["fire_index"] == frame.json()["fire_index"][12][10]
            assert cell["lat"] == latest["domain"]["lats"][12]
            assert client.get(f"{base}/frames/1").json()["detail"]["code"] == "FRAME_NOT_FOUND"
            assert client.get(f"{base}/frames/72/cells/70/0").status_code == 422
            assert client.get(f"{base}/zones").json()[0]["peak_fire_index"] == 42
            assert len(client.get(f"{base}/zones/huaraz").json()["series"]) == 25
            assert client.get(f"{base}/zones/otra").status_code == 404
            assert client.get("/api/zona/huaraz").json()["gfs_tmin"] is None
            assert client.get("/api/v1/status").json()["availability"] == "ready"
    assert calls == [("POST", "/predict-sample"), ("GET", "/metadata")]
    assert store.list("live") == []


def test_live_refresh_passes_full_window_and_rejects_partial_output(bundle, storage, monkeypatch):
    issue, prediction, metadata = bundle
    cfg, store = storage
    cfg = replace(cfg, mode="live")
    start = issue - timedelta(hours=169)
    grid = np.full((245, 17, 13, 4), 285.0, dtype=np.float32)
    times = np.array([(start + timedelta(hours=h)).strftime(pipeline.TIME_FORMAT) for h in range(245)])

    def get_gfs(**kwargs):
        assert kwargs == {"past_hours": 169, "forecast_hours": 76}
        return grid, times

    def model(_client, method, path, **kwargs):
        if path == "/health":
            return {"model_ready": True}
        if path == "/metadata":
            return metadata
        assert path == "/fire-index"
        request = kwargs["json"]
        assert request["issued_at_utc"] == iso_utc(issue)
        assert request["target_start_utc"] == times[169]
        assert request["times"] == times[1:].tolist()
        assert len(request["gfs"]) == 244
        assert request["allow_demo_fallback"] is False
        return prediction

    monkeypatch.setattr(pipeline, "get_gfs_forecast", get_gfs)
    monkeypatch.setattr(pipeline, "model_json", model)
    emission_id = pipeline.refresh(cfg, store)
    published = store.emission("live", emission_id)
    assert published["status"] == "live"
    assert published["issued_at_kind"] == "platform_reference"
    assert store.zones("live", emission_id)[0]["legacy"]["gfs_tmin"] == 11.9
    assert pipeline.refresh(cfg, store) == emission_id
    assert len(store.list("live")) == 1
    prediction["frames"] = prediction["frames"][:-1]
    with pytest.raises(pipeline.RefreshError, match="contrato v2"):
        pipeline.refresh(cfg, store)
    assert store.frame("live", emission_id, 72)[0]["lead_hours"] == 72


def test_unconfigured_model_surfaces_error_without_gfs_download(storage, monkeypatch):
    cfg, _ = storage

    def model(_client, method, path, **kwargs):
        assert path == "/health"
        return {"model_ready": False}

    monkeypatch.setattr(pipeline, "model_json", model)
    with TestClient(main.create_app(replace(cfg, mode="live"))) as client:
        deadline = time.monotonic() + 3
        while client.get("/api/v1/status").json()["last_error"] is None and time.monotonic() < deadline:
            time.sleep(0.01)
        response = client.get("/api/v1/emissions/latest")
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "MODEL_WEIGHTS_MISSING"
        assert response.headers["retry-after"] == "300"
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/status").json()["availability"] == "unavailable"


def test_outage_keeps_stale_emission_and_failed_write_rolls_back(bundle, storage, monkeypatch):
    issue, prediction, _ = bundle
    cfg, store = storage
    older = iso_utc(issue - timedelta(hours=4))
    summary = {"issued_at_utc": prediction["issued_at_utc"], "stored_at_utc": older, "status": "demo"}
    frames = [{"lead_hours": 0, "fire_index": [[42]]}]
    emission_id = store.publish("demo", summary, frames, [])
    changed = copy.copy(summary)
    changed["stored_at_utc"] = iso_utc(issue)

    with pytest.raises(sqlite3.IntegrityError):
        store.publish("demo", changed, frames * 2, [])
    assert store.emission("demo", emission_id)["stored_at_utc"] == older
    assert store.frame("demo", emission_id, 0)[0] == frames[0]

    def outage(*args):
        raise pipeline.RefreshError("MODEL_UNAVAILABLE", "Modelo caído.")

    monkeypatch.setattr(main, "utc_now", lambda: issue)
    monkeypatch.setattr(main, "refresh", outage)
    with TestClient(main.create_app(cfg)) as client:
        deadline = time.monotonic() + 3
        while client.get("/api/v1/status").json()["last_error"] is None and time.monotonic() < deadline:
            time.sleep(0.01)
        status = client.get("/api/v1/status").json()
        assert status["last_error"]["code"] == "MODEL_UNAVAILABLE"
        assert status["availability"] == "stale"
        assert client.get("/api/v1/emissions/latest").json()["freshness"] == "stale"
        assert client.get(f"/api/v1/emissions/{emission_id}/frames/0").json() == frames[0]
