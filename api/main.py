"""API de Recetas-video. Ejecuta: uvicorn main:app --reload"""
import json
import os
import queue
import shutil
import tempfile
import threading
import time

from dotenv import load_dotenv

load_dotenv()

from fastapi import APIRouter, FastAPI, File, Form, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from agentes import cache, orquestador, trabajos  # noqa: E402

app = FastAPI(title="Recetas-video")
# "*" sin cookies: el panel de Deska corre con origen opaco (Origin: null) y solo acepta
# respuestas con Access-Control-Allow-Origin: *. La API no usa sesiones, así que es seguro.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
rutas = APIRouter()

MAX_MB = 80


class Pedido(BaseModel):
    url: str
    con_menu: bool = True
    despensa: list[str] = []
    usar_cache: bool = True


LATIDO_SEG = float(os.getenv("LATIDO_SEG", "8"))
LIMITE_SEG = float(os.getenv("LIMITE_SEG", "480"))


def _transmitir(trabajo_kwargs: dict, al_final=lambda: None) -> StreamingResponse:
    """Corre el orquestador en un hilo y manda una línea JSON por evento."""
    q: queue.Queue = queue.Queue()

    def trabajo():
        try:
            final = orquestador.correr(avisar=lambda a, d: q.put({"agente": a, **d}), **trabajo_kwargs)
            q.put({"agente": "fin", "resultado": final})
        except Exception as e:  # mostrar el error en la UI en lugar de colgarse
            q.put({"agente": "error", "mensaje": f"{type(e).__name__}: {e}"})
        finally:
            al_final()
            q.put(None)

    threading.Thread(target=trabajo, daemon=True).start()

    def flujo():
        inicio = time.monotonic()
        while True:
            try:
                ev = q.get(timeout=LATIDO_SEG)
            except queue.Empty:
                segundos = int(time.monotonic() - inicio)
                if segundos > LIMITE_SEG:
                    ev = {"agente": "error", "mensaje": "Esto tardó demasiado. Prueba con un video más corto o vuelve a intentar"}
                    yield json.dumps(ev, ensure_ascii=False) + "\n"
                    return
                # Latido: mantiene viva la conexión y le dice a la pantalla que seguimos trabajando.
                ev = {"agente": "latido", "segundos": segundos}
            if ev is None:
                return
            yield json.dumps(ev, ensure_ascii=False) + "\n"

    return StreamingResponse(flujo(), media_type="application/x-ndjson")


@rutas.get("/salud")
def salud():
    return {"ok": True}


@rutas.get("/guardadas")
def guardadas():
    """Recetas ya procesadas (respaldo para la demo)."""
    return cache.listar()


@rutas.post("/receta")
def receta(p: Pedido):
    return _transmitir({"url": p.url, "con_menu": p.con_menu, "despensa": p.despensa, "usar_cache": p.usar_cache})


@rutas.post("/receta/archivo")
def receta_archivo(video: UploadFile = File(...), con_menu: bool = Form(True)):
    """Plan B cuando TikTok/Instagram bloquean la descarga: el usuario sube el video."""
    carpeta = tempfile.mkdtemp(prefix="subido_")
    ruta = os.path.join(carpeta, "video" + os.path.splitext(video.filename or ".mp4")[1])
    with open(ruta, "wb") as f:
        shutil.copyfileobj(video.file, f, length=1024 * 1024)
    if os.path.getsize(ruta) > MAX_MB * 1024 * 1024:
        shutil.rmtree(carpeta, ignore_errors=True)
        return StreamingResponse(iter([json.dumps({"agente": "error", "mensaje": f"El video pesa más de {MAX_MB} MB"}) + "\n"]),
                                 media_type="application/x-ndjson")
    return _transmitir({"archivo": ruta, "con_menu": con_menu}, al_final=lambda: shutil.rmtree(carpeta, ignore_errors=True))


def _guardar_subida(video: UploadFile) -> tuple[str, str]:
    carpeta = tempfile.mkdtemp(prefix="subido_")
    ruta = os.path.join(carpeta, "video" + os.path.splitext(video.filename or ".mp4")[1])
    with open(ruta, "wb") as f:
        shutil.copyfileobj(video.file, f, length=1024 * 1024)
    if os.path.getsize(ruta) > MAX_MB * 1024 * 1024:
        shutil.rmtree(carpeta, ignore_errors=True)
        raise HTTPException(413, f"El video pesa más de {MAX_MB} MB")
    return carpeta, ruta


# Flujo por trabajos (lo usa la web): pedir → id al instante → preguntar cómo va.
@rutas.post("/trabajos")
def crear_trabajo(p: Pedido):
    t, repetido = trabajos.iniciar(url=p.url, con_menu=p.con_menu, despensa=p.despensa, usar_cache=p.usar_cache)
    return {"id": t.id, "repetido": repetido}


@rutas.post("/trabajos/archivo")
def crear_trabajo_archivo(video: UploadFile = File(...), con_menu: bool = Form(True)):
    carpeta, ruta = _guardar_subida(video)
    t, _ = trabajos.iniciar(archivo=ruta, con_menu=con_menu, al_final=lambda: shutil.rmtree(carpeta, ignore_errors=True))
    return {"id": t.id, "repetido": False}


@rutas.get("/trabajos/{tid}")
def ver_trabajo(tid: str, desde: int = 0):
    t = trabajos.obtener(tid)
    if not t:
        raise HTTPException(404, "No encontramos ese trabajo: el servidor se reinició. Vuelve a intentar")
    return t.vista(desde)


# Las mismas rutas en la raíz (Render, local) y bajo /api (Vercel Services no quita el prefijo de la URL).
app.include_router(rutas)
app.include_router(rutas, prefix="/api")
