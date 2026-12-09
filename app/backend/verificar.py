"""Verifica por HTTP la integración de la plataforma y el modelo."""

import argparse
from datetime import timedelta

import httpx

from .pipeline import LEADS, TIME_FORMAT, fetch_live_gfs, iso_utc, model_json, utc_now, validate_prediction


def verify_platform(client):
    response = client.get("/api/v1/emissions/latest")
    response.raise_for_status()
    emission = response.json()
    if [hour["lead_hours"] for hour in emission["hours"]] != list(LEADS):
        raise ValueError("La última emisión debe contener los 25 plazos de 0 a 72 horas.")

    base = f"/api/v1/emissions/{emission['id']}"
    frame_url = f"{base}/frames/0"
    paths = (frame_url, f"{frame_url}/cells/0/0", f"{base}/zones")
    results = []
    for path in paths:
        response = client.get(path)
        response.raise_for_status()
        results.append(response.json())
    frame, cell, zones = results

    index = frame["fire_index"]
    if len(index) != 70 or any(len(row) != 35 for row in index):
        raise ValueError("El ICP debe tener una grilla de 70 × 35.")
    if not all(0 <= value <= 100 for row in index for value in row):
        raise ValueError("El ICP de la emisión tiene valores fuera de 0–100.")
    if cell["fire_index"] != index[0][0] or cell["valid_at_utc"] != frame["valid_at_utc"] or len(zones) != 6:
        raise ValueError("La celda o los resúmenes por zona no coinciden con la emisión.")
    print(f"Plataforma OK · emisión {emission['id']} ({emission['status']}) · 25 mapas · 6 zonas")


def verify_real_input(client):
    anchor = utc_now().replace(minute=0, second=0, microsecond=0)
    grid, times = fetch_live_gfs(anchor)
    issue = iso_utc(anchor)
    request = {
        "issued_at_utc": issue,
        "target_start_utc": anchor.strftime(TIME_FORMAT),
        "times": times,
        "gfs": grid.tolist(),
        "allow_demo_fallback": True,
    }
    downscale = model_json(client, "POST", "/downscale", json=request)
    if [frame["lead_hours"] for frame in downscale["frames"]] != list(LEADS):
        raise ValueError("La superresolución no devolvió los 25 plazos.")
    if downscale["frames"][-1]["valid_at_utc"] != iso_utc(anchor + timedelta(hours=72)):
        raise ValueError("El último mapa no corresponde al plazo +72 h.")

    indexed = model_json(client, "POST", "/fire-index", json=request)
    metadata = model_json(client, "GET", "/metadata")
    prediction = validate_prediction(indexed, metadata, issue, indexed["status"])
    print(f"Modelo OK · entrada Open-Meteo GFS {grid.shape} · 25 mapas e ICP · inferencia {prediction.status}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plataforma", default="http://127.0.0.1:3000")
    parser.add_argument("--modelo", default="http://127.0.0.1:8002")
    parser.add_argument("--gfs-real", action="store_true", help="Prueba también el modelo con 244 horas de Open-Meteo.")
    args = parser.parse_args()
    try:
        with httpx.Client(base_url=args.plataforma, trust_env=False, timeout=15) as platform:
            verify_platform(platform)
        if args.gfs_real:
            with httpx.Client(base_url=args.modelo, trust_env=False, timeout=300) as model:
                verify_real_input(model)
    except (httpx.HTTPError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Verificación incompleta: {exc}\n")


if __name__ == "__main__":
    main()
