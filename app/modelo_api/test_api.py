"""Pruebas automatizadas del servicio FastAPI y del pipeline completo v12 + índice de incendio."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = REPO_ROOT / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from modelo.features import CG, FE_DIM, L, NR, UNet, build_static_tensors  # noqa: E402
from modelo.fire_index import compute_fire_conditions  # noqa: E402
from modelo.predict import DownscalingEngine  # noqa: E402
from modelo_api.main import _synthetic_gfs_sample, app  # noqa: E402


def test_health_and_metadata():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is True
        assert body["status_mode"] in ("live", "unconfigured")

        m_south = client.get("/metadata?orientation_out=row0_south")
        m_north = client.get("/metadata?orientation_out=row0_north")
        assert m_south.status_code == 200
        assert m_north.status_code == 200
        d_south = m_south.json()["domain"]
        d_north = m_north.json()["domain"]
        assert d_south["orientation"] == "row0_south"
        assert d_north["orientation"] == "row0_north"
        assert d_south["lats"][0] < d_south["lats"][-1]
        assert d_north["lats"][0] > d_north["lats"][-1]


def test_predict_sample_and_orientation():
    with TestClient(app) as client:
        r = client.post("/predict-sample", json={"orientation_out": "row0_south", "allow_demo_fallback": True})
        assert r.status_code == 200
        data = r.json()
        assert data["schema_version"] == "2"
        assert data["step_hours"] == 3
        assert len(data["frames"]) == 25
        assert [f["lead_hours"] for f in data["frames"]][:3] == [0, 3, 6]
        assert data["frames"][-1]["lead_hours"] == 72

        f0 = data["frames"][0]
        assert len(f0["rh"]) == 70 and len(f0["rh"][0]) == 35
        assert len(f0["fire_index"]) == 70 and len(f0["fire_index"][0]) == 35
        fi_arr = np.array(f0["fire_index"])
        assert fi_arr.min() >= 0 and fi_arr.max() <= 100

        assert len(data["zones"]) == 6
        peaks = [z["peak_fire_index"] for z in data["zones"]]
        assert peaks == sorted(peaks, reverse=True)

        r_north = client.post("/predict-sample", json={"orientation_out": "row0_north", "allow_demo_fallback": True})
        assert r_north.status_code == 200
        assert np.allclose(
            np.array(r_north.json()["frames"][0]["temp_c"]),
            np.flipud(np.array(f0["temp_c"])),
        )


def test_rejects_celsius_or_bad_shape():
    gfs, times = _synthetic_gfs_sample(hours=32)
    gfs_celsius = gfs.copy()
    gfs_celsius[..., 1] -= 273.15  # error común: enviar °C en vez de K

    with TestClient(app) as client:
        r = client.post(
            "/downscale",
            json={"times": times, "gfs": gfs_celsius.tolist(), "allow_demo_fallback": True},
        )
        assert r.status_code == 422

        r_shape = client.post(
            "/downscale",
            json={"times": times, "gfs": gfs[:, :10, :, :].tolist(), "allow_demo_fallback": True},
        )
        assert r_shape.status_code == 422


def test_503_when_weights_missing_and_no_fallback(tmp_path: Path, monkeypatch):
    eng = DownscalingEngine(models_dir=tmp_path)
    eng.load()
    assert eng.ready is False
    monkeypatch.setattr("modelo_api.main.ENGINE", eng)

    gfs, times = _synthetic_gfs_sample(hours=32)
    with TestClient(app) as client:
        r = client.post(
            "/fire-index",
            json={"times": times, "gfs": gfs.tolist(), "target_start_utc": times[0], "horizon_hours": 24, "allow_demo_fallback": False},
        )
        assert r.status_code == 503
        assert r.json()["detail"]["code"] == "MODEL_WEIGHTS_MISSING"


def test_fire_index_altitude_mask_and_uphill_sensitivity():
    dem = np.full((70, 35), 3000.0, dtype=np.float32)
    # Ladera ascendente hacia el este en la fila 20..40 y nevado > 5000 m en las filas 55..69
    dem[:, 10:25] += np.linspace(0.0, 900.0, 15, dtype=np.float32)[None, :]
    dem[55:, :] = 5200.0

    fields = np.zeros((2, 70, 35, 4), dtype=np.float32)
    fields[..., 0] = 28.0  # RH muy baja (%)
    fields[..., 1] = 273.15 + 20.0  # 20 °C
    fields[0, ..., 2] = 6.0  # viento hacia el este (ladera arriba)
    fields[1, ..., 2] = -6.0  # viento hacia el oeste (ladera abajo)

    out = compute_fire_conditions(fields, dem)
    idx = out["index"]
    assert idx[0, 30, 18] > idx[1, 30, 18]  # viento ladera arriba > ladera abajo
    assert (idx[:, 55:, :] == 0).all()  # nevados por encima de 5000 m enmascarados


def test_live_unet_pipeline_roundtrip(tmp_path: Path):
    """Verifica el flujo completo v12 (features + UNet + bands + 00 UTC Ridge + suavizado) con artefactos sintéticos."""
    fe_unet = ["gamma", "rhstar", "dtr", "insol", "sx", "le"]
    glat = np.round(np.arange(-7.25, -11.25 - 1e-9, -0.25), 2).astype(np.float32)
    glon = np.round(np.arange(-79.0, -76.0 + 1e-9, 0.25), 2).astype(np.float32)
    wlat = np.linspace(-10.26, -8.40, 70, dtype=np.float32)
    wlon = np.linspace(-78.03, -77.10, 35, dtype=np.float32)
    dem = np.linspace(1500.0, 4400.0, 70 * 35, dtype=np.float32).reshape(70, 35)

    n_fe = sum(FE_DIM[k] for k in fe_unet)
    stats = {
        "CLIM": np.broadcast_to(np.array([65.0, 285.0, 0.0, 0.5], np.float32), (24, 70, 35, 4)).copy(),
        "CLIMGX": np.broadcast_to(np.array([65.0, 285.0, 0.0, 0.5], np.float32), (24, 17, 13, 4)).copy(),
        "CLIMGI": np.broadcast_to(np.array([65.0, 285.0, 0.0, 0.5], np.float32), (24, 70, 35, 4)).copy(),
        "ASD": np.array([15.0, 2.0, 2.0, 2.0], np.float32),
        "mu_x": np.array([65.0, 285.0, 0.0, 0.5], np.float32),
        "sd_x": np.array([15.0, 4.0, 2.0, 2.0], np.float32),
        "mu_xa": np.zeros(4, np.float32),
        "sd_xa": np.array([10.0, 2.5, 1.5, 1.5], np.float32),
        "mu_y": np.array([65.0, 285.0, 0.0, 0.5], np.float32),
        "sd_y": np.array([15.0, 4.0, 2.0, 2.0], np.float32),
        "wx_mu": np.zeros(3, np.float32),
        "wx_sd": np.ones(3, np.float32),
        "rx_mu": np.array([65.0, 285.0, 1.5] * 3, np.float32),
        "rx_sd": np.ones(9, np.float32) * 5.0,
        "ins_mu": np.array([0.2, 0.2], np.float32),
        "ins_sd": np.array([0.3, 0.3], np.float32),
        "fe_unet": np.array(fe_unet),
        "feu_mu": np.zeros(n_fe, np.float32),
        "feu_sd": np.ones(n_fe, np.float32),
        "CT": np.ones((70, 35), np.float32),
        "ST": np.zeros((70, 35), np.float32),
        "W_00": np.zeros((70 * 35, 21, 4), np.float32),
        "dem": dem,
        "wrf_lats": wlat,
        "wrf_lons": wlon,
        "gfs_lats": glat,
        "gfs_lons": glon,
    }
    stats["W_00"][:, -1, :] = np.array([65.0, 285.0, 0.0, 0.5], np.float32)
    np.savez_compressed(tmp_path / "stats_full.npz", **stats)

    st_t = build_static_tensors(stats, "cpu")
    cin = 4 * L + 4 + 3 + NR + 4 + 2 + 2 + int(st_t["STATIC"].shape[0]) + 2 + n_fe
    model = UNet(cin=cin, w=64, coarse=True, cg=CG, opt={"coarse": True, "insol": True, "fe": True, "lin": True}, sgrid=st_t["SGRID"])
    torch.save(model.state_dict(), tmp_path / "unet_FULL_lineal_s0.pt")

    eng = DownscalingEngine(models_dir=tmp_path, device="cpu")
    eng.load()
    assert eng.ready is True
    assert len(eng.models) == 1

    gfs, times = _synthetic_gfs_sample(hours=244, start_utc="2026120100")
    res = eng.predict_horizon(gfs, times, target_start_utc=times[168], horizon_hours=72, step_hours=3, allow_demo_fallback=False)
    assert res.status == "live"
    assert res.seeds_used == 1
    assert res.fields.shape == (25, 70, 35, 4)
    assert np.isfinite(res.fields).all()
    assert (res.fields[..., 0] >= 0.0).all() and (res.fields[..., 0] <= 100.0).all()


def test_export_artifacts_roundtrip(tmp_path: Path):
    """Verifica que export_app_artifacts.py genere stats_full.npz compatible con DownscalingEngine."""
    import importlib.util

    exp_path = REPO_ROOT / "models" / "05_modelo_final" / "export_app_artifacts.py"
    spec = importlib.util.spec_from_file_location("export_app_artifacts", exp_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    data_dir = tmp_path / "data"
    out_dir = tmp_path / "models"
    data_dir.mkdir()
    out_dir.mkdir()

    gfs, times = _synthetic_gfs_sample(hours=60, start_utc="2026060100")
    y_wrf = np.broadcast_to(np.array([65.0, 285.0, 0.2, 0.3], np.float32), (60, 70, 35, 4)).copy()
    glat = np.round(np.arange(-7.25, -11.25 - 1e-9, -0.25), 2).astype(np.float32)
    glon = np.round(np.arange(-79.0, -76.0 + 1e-9, 0.25), 2).astype(np.float32)
    wlat = np.linspace(-10.26, -8.40, 70, dtype=np.float32)
    wlon = np.linspace(-78.03, -77.10, 35, dtype=np.float32)
    dem = np.linspace(1500.0, 4400.0, 70 * 35, dtype=np.float32).reshape(70, 35)

    np.savez_compressed(data_dir / "train.npz", X=gfs, Y=y_wrf, times=np.array(times))
    np.savez_compressed(data_dir / "static.npz", dem=dem, wrf_lats=wlat, wrf_lons=wlon, gfs_lats=glat, gfs_lons=glon)

    stats_file = mod.export_artifacts(str(data_dir), str(out_dir))
    assert stats_file.exists()
    st_data = dict(np.load(stats_file, allow_pickle=False))
    for req_key in ("CLIM", "CLIMGX", "CLIMGI", "ASD", "W_00", "CT", "ST", "fe_unet", "feu_mu", "feu_sd"):
        assert req_key in st_data

