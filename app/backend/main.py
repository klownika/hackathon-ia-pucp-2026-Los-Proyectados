"""
API del producto.  Correr desde la raíz del repo:
    uvicorn app.backend.main:app --reload --app-dir .
Docs automáticas: http://localhost:8000/docs
"""
import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from backend.pipeline import CACHE, correr   # noqa: E402

CADA_HORAS = 3


async def ciclo():
    while True:
        try:
            await asyncio.to_thread(correr)
            print("[api] pronóstico actualizado")
        except Exception as e:                 # Open-Meteo caído -> se sigue sirviendo el último ultimo.json
            print("[api] el pipeline falló, sigo con la caché:", e)
        await asyncio.sleep(CADA_HORAS * 3600)


@asynccontextmanager
async def lifespan(app):
    tarea = asyncio.create_task(ciclo())
    yield
    tarea.cancel()


app = FastAPI(title="Hackathon IA PUCP · API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET"], allow_headers=["*"])


def ultimo():
    f = CACHE / "ultimo.json"
    if not f.exists():
        raise HTTPException(503, "Generando el primer pronóstico, intenta en un minuto")
    return json.loads(f.read_text(encoding="utf-8"))


@app.get("/api/estado")
def estado():
    d = ultimo()
    return {k: d.get(k) for k in ("generado", "desde", "hasta", "segundos", "modelo", "static")}


@app.get("/api/zonas")
def zonas():
    return [{k: z[k] for k in ("id", "nombre", "lat", "lon", "altitud", "tmin", "gfs_tmin", "viento_max", "alertas")}
            for z in ultimo()["zonas"].values()]


@app.get("/api/zona/{zid}")
def zona(zid: str):
    z = ultimo()["zonas"].get(zid)
    if not z:
        raise HTTPException(404, "Zona no encontrada")
    return z


DIST = APP / "frontend" / "dist"                # build de React (npm run build)
if DIST.exists():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="front")
